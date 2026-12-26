//! What the engine holds to create and open encrypted files: the key manager, the database it
//! belongs to and the suite new files use.

use std::fmt;
use std::sync::Arc;

use parking_lot::Mutex;

use super::cipher::FileCipher;
use super::header::CryptoHeader;
use super::identity::{DbId, FileKind};
use super::kdf::FileKey;
use super::keys::KeyManager;
use super::suite::CipherSuite;
use crate::error::EncryptionError;

/// Creates and opens the encrypted files of one database.
///
/// Cheap to clone: it shares the key manager.
#[derive(Clone)]
pub struct EncryptionContext {
	key_manager: Arc<dyn KeyManager>,
	db_id: DbId,
	suite: CipherSuite,
	/// The key ids the manager has been asked to make available, shared by the clones of the
	/// context so that the database as a whole asks once for each.
	prepared: Arc<Mutex<Vec<u32>>>,
}

impl fmt::Debug for EncryptionContext {
	fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
		f.debug_struct("EncryptionContext")
			.field("db_id", &self.db_id)
			.field("suite", &self.suite)
			.finish_non_exhaustive()
	}
}

impl EncryptionContext {
	/// The context of the database `db_id`, whose new files are sealed with `suite`.
	///
	/// `suite` is the one persisted with the database when it was created, never a fresh answer
	/// of `CipherSuite::resolve_auto`. Existing files keep the suite their headers name.
	pub fn new(key_manager: Arc<dyn KeyManager>, db_id: DbId, suite: CipherSuite) -> Self {
		Self {
			key_manager,
			db_id,
			suite,
			prepared: Arc::default(),
		}
	}

	/// The database the context belongs to.
	pub fn db_id(&self) -> DbId {
		self.db_id
	}

	/// The suite new files are sealed with.
	pub fn suite(&self) -> CipherSuite {
		self.suite
	}

	/// The key manager, for callers that need its state.
	pub fn key_manager(&self) -> &Arc<dyn KeyManager> {
		&self.key_manager
	}

	/// Makes the roots of `key_ids` available, which may be slow: call it when the database is
	/// opened, with the active key id and every key id found in the files. Creating and opening
	/// files afterwards never waits on a key provider.
	///
	/// The manager is asked for each key id once: an id that an earlier call made available is not
	/// asked for again, by this context or by a clone of it, so a database whose files are all
	/// under one key asks once however many files it opens, and nothing that happens after the
	/// open reaches a provider. A call that fails marks nothing. To ask again, because the keys in
	/// use changed or because the manager lost what it had, call [`refresh`](Self::refresh).
	pub fn prepare(&self, key_ids: &[u32]) -> Result<(), EncryptionError> {
		let mut missing: Vec<u32> = Vec::new();
		{
			let done = self.prepared.lock();
			for &key_id in key_ids {
				if !done.contains(&key_id) && !missing.contains(&key_id) {
					missing.push(key_id);
				}
			}
		}
		if missing.is_empty() {
			return Ok(());
		}
		self.key_manager.prepare(&missing)?;
		self.mark_prepared(&missing);
		Ok(())
	}

	/// Asks the manager for the roots of `key_ids` whether or not they were asked for before. For
	/// when the keys in use changed, or a manager that serves its roots from a cache has lost one.
	pub fn refresh(&self, key_ids: &[u32]) -> Result<(), EncryptionError> {
		self.key_manager.prepare(key_ids)?;
		self.mark_prepared(key_ids);
		Ok(())
	}

	/// Asks the manager again for the active key and for every key that was asked for before.
	///
	/// The active key must be made available, and its failure is the answer. A key that was asked
	/// for before and that the manager has retired or no longer knows is left out of what the
	/// context remembers, since nothing can be opened with it any more, and is not an error here.
	pub fn refresh_in_use(&self) -> Result<(), EncryptionError> {
		let active = self.key_manager.active_key_id();
		self.refresh(&[active])?;
		let others: Vec<u32> =
			self.prepared.lock().iter().copied().filter(|&key_id| key_id != active).collect();
		for key_id in others {
			match self.key_manager.prepare(&[key_id]) {
				Ok(()) => {}
				Err(EncryptionError::KeyRetired | EncryptionError::UnknownKeyId) => {
					self.prepared.lock().retain(|&done| done != key_id);
				}
				Err(err) => return Err(err),
			}
		}
		Ok(())
	}

	/// Remembers that the manager made the roots of `key_ids` available.
	fn mark_prepared(&self, key_ids: &[u32]) {
		let mut done = self.prepared.lock();
		for &key_id in key_ids {
			if !done.contains(&key_id) {
				done.push(key_id);
			}
		}
	}

	/// Starts a new file of `file_kind` and id `file_id` under the active key: draws a fresh salt,
	/// derives the file's key, seals the header and returns it with the cipher that seals the
	/// file's blocks.
	///
	/// Always call this for a new writer, including a retry of the same file id and the output of
	/// a repair: a new call is a new salt, and a salt is never used twice. `covered` is what the
	/// file wants authenticated along with its header, see `CryptoHeader::seal`.
	pub fn create_file(
		&self,
		file_kind: FileKind,
		file_id: u64,
		covered: &[u8],
	) -> Result<(CryptoHeader, FileCipher), EncryptionError> {
		let mut key = FileKey::generate(
			self.key_manager.as_ref(),
			self.db_id,
			self.suite,
			file_kind,
			file_id,
		)?;
		let header = CryptoHeader::seal(&mut key, covered)?;
		Ok((header, FileCipher::new(key)?))
	}

	/// Opens an existing file that `header` was read from, which can open blocks but not seal.
	///
	/// The checks run in this order, and the first failure is the answer: the header is for this
	/// database (`DbIdMismatch`), for the file the caller is opening (`FileIdMismatch`), under a
	/// key the manager can read with (`UnknownKeyId`, `KeyRetired`, or what the manager fails
	/// with), and authentic under it (`WrongKey`). No block is touched before all of them pass, and
	/// none of them is a reason to repair or delete the file.
	pub fn open_file(
		&self,
		header: &CryptoHeader,
		file_kind: FileKind,
		file_id: u64,
		covered: &[u8],
	) -> Result<FileCipher, EncryptionError> {
		if header.identity.db_id != self.db_id {
			return Err(EncryptionError::DbIdMismatch);
		}
		if header.identity.file_kind != file_kind || header.identity.file_id != file_id {
			return Err(EncryptionError::FileIdMismatch);
		}
		let mut key =
			FileKey::for_reading(self.key_manager.as_ref(), header.identity, header.salt)?;
		header.verify(&mut key, covered)?;
		FileCipher::new(key)
	}

	/// Decodes the header at the start of `bytes` and opens the file it belongs to, see
	/// `open_file`. A header that is not well formed is `MalformedHeader` or
	/// `UnsupportedVersion`, see `CryptoHeader::decode`.
	pub fn open_file_from_bytes(
		&self,
		bytes: &[u8],
		file_kind: FileKind,
		file_id: u64,
		covered: &[u8],
	) -> Result<FileCipher, EncryptionError> {
		self.open_file(&CryptoHeader::decode(bytes)?, file_kind, file_id, covered)
	}
}

            
           
                        

              
                                                   
                                    
                                                
                                    

                                                                                           

                     
                              
  

                                          
                                                         
  

                                                                                    
                                                                              
  

                                                   
                                                                     
                                                      
                                                              
       
  

        
                                                                               
                       
                                                                                   
                       
                                  
                                                     
                                                                       
                               
                                      

                                                                                        
                                
                                                     

                                 
                                         
                                            
                                          
                                                   
      
                                                 
                                         
                                                  
                                                                          
    
   
  

        
                                                                  
                     
                                                 
                                                                              
                                                                                
                                      
                                    
                                              

                                                                                
                                                         
                                       
                                       
                                                   
                                                    
                       
  

        
                                                      
                     
                                               
                                                         
                                                                                 
                                            

                                   
                                                                        
                                            

                                                                      
                                                                          
                                                        
                                                   
                                                    
                                                                                    
  

        
                                                                       
                     
                                                 
                                                                    

                                                                
                                        
                                         
                                
                          
    
             
                                                                   
                                
    

                                                                    
             
                                                               
                                  
    
             
                                                               
                                  
    

                                             
             
                                                                    
                                
    
  

        
                                                                 
                     
                                               
                                   
                                                 
                                                                       
                                           

                                         
                                                                
             
                                                                         
                                
    

                                                                                          
                                                                            
                                                        
             
                                                
                                                 
                  
                            
    

                            
                                   
                            
             
                                                                 
                              
    
  

                                                                                
                           

                               
                                  
    
   

                                                 
         
   

                                                                                              
                                           
   
  

        
                                                      
                        
                                    
                              
            
                                   
     
                                                                   
    
                                                                   
                                                                                      
                                                                                  
                                                                                    
  

        
                                                                             
                     
                                                                                        
                                                   
                                               
                                                 
                           
                                                                                            
                                 
                                                                                              

                                                                     
                                         
                                                             
                                                                                          
                                                          
                                                                                         
                                                           
                                   
                                                           
                                                           
                                                                           
                                                               
                                                              
                                                                 
                                                                
    
                                         
                          
                       
                                                                        
                    
                          
     
              
                                                                   
                                     
                                                    
     
              
                                                                                   
             
               
     
   

                                                                                         
                                                                 
                             
                   
             
                                                                                          
                  
                            
    
  

        
                                                                     
                     
                                                 
                                                                    
                       
                                                                                 
                                                                  
   
  

                                                                                 
                  
                            
                                           
                                        
  

                
                         
                  
                                                         
                                               
                                                      
     
   

                                    
                            
   
  

                               
                                  
                             
   

                                                
                               
   

                                                                                             
                              
   

                                                                     
                                            
                                                             
                                            
                                                   
       
    
                              
   
  

                                                               
                                                                                     
  

        
                                                                
                           
                                                     
                                  
                          

                                   
                                                                             

                                                                                            
                                                       
                             
                                  
                            
                                           

                                 
                                                     
                                  
                                                    
                             
                                                                             

                                                                           
                                     
                               
                                
                          
    
                               
                                  
  

        
                                                    
                           
                                  
                                                             
                                           
                                         

                                                              
                             
                                                                                          

                                                                      
                                                                               
                                                                            
                                  
  

        
                                                                                        
                           
                                                     
                                                     
                                  
                                
                             
                                                    

                                                                                              
                                          
                                         
                                
                                                                        
                                                           
                             
                                  

                                                                                  
                                  
                                
                                        
                                
                                                                                             

                                                                                           
                                                             
                                              
                                         
  

        
                                                                      
                     
                                               
                            
                                                 
                             
                                                                             
                                                                            

                                         
                                                        
                                                
                                                                               

                           
                                          
                                          
  
 
