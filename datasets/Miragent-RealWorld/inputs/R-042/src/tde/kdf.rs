//! The key of one file, derived from a root key, a fresh salt and the identity of the file.
//!
//! No key manager decides which key a file is sealed under: the engine always derives it, so a
//! manager cannot make two files share one, even by returning the same root for every id. A file
//! key is
//!
           
                                                                                   
                                                                                                 
       
//!
//! with `LABEL = "surrealkv/tde/v1/dek"`, expanded to 32 bytes. The salt is drawn from the OS
//! random number generator for every writer, so two files never share a key unless the
//! generator fails.
//!
//! The tag of the file header is made with a second key from the same extraction, whose label is
//! `"surrealkv/tde/v1/hdr"` and whose other inputs are the same. It is a different key, so the
//! header's tag never uses one of the data key's nonces, and it is used for exactly one message.

use std::fmt;

use hkdf::Hkdf;
use sha2::Sha256;
use zeroize::Zeroizing;

use super::identity::{DbId, FileIdentity, FileKind, DB_ID_LEN};
use super::keys::{KeyManager, KeyState, ROOT_KEY_LEN};
use super::random::{fresh_salt, SALT_LEN};
use super::suite::CipherSuite;
use crate::error::{EncryptionError, KeyProviderFailure};

/// Length in bytes of a file key.
pub const FILE_KEY_LEN: usize = 32;

/// Context label of the key that seals a file's data.
const DEK_LABEL: &[u8] = b"surrealkv/tde/v1/dek";

/// Context label of the key that authenticates a file's header. Same length as `DEK_LABEL`.
const HDR_LABEL: &[u8] = b"surrealkv/tde/v1/hdr";

/// Length of the `info` input: the label, suite, file kind, key id, file id and database id.
const INFO_LEN: usize = DEK_LABEL.len() + 1 + 1 + 4 + 8 + DB_ID_LEN;

/// How often the active key is looked up again when a rotation moves it between two questions.
const ACTIVE_KEY_ATTEMPTS: usize = 4;

/// The key of one file, and the identity and salt it was derived for.
///
/// Single-use on purpose: it is not `Clone` and is consumed by `FileCipher::new`. Only a key
/// made by [`generate`](Self::generate), which draws the salt itself, can be used to seal; a
/// key rebuilt from an existing file's header can only open, because sealing with it would
/// start a new nonce sequence under a key that has already been used.
///
/// It prints no key material.
pub struct FileKey {
	identity: FileIdentity,
	salt: [u8; SALT_LEN],
	dek: Zeroizing<[u8; FILE_KEY_LEN]>,
	/// The key that authenticates the file header, `None` once it has been used: it makes or
	/// checks exactly one tag.
	header_key: Option<Zeroizing<[u8; FILE_KEY_LEN]>>,
	can_seal: bool,
}

impl fmt::Debug for FileKey {
	fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
		f.debug_struct("FileKey")
			.field("identity", &self.identity)
			.field("can_seal", &self.can_seal)
			.finish_non_exhaustive()
	}
}

impl FileKey {
	/// The key for a file that is about to be written, under the manager's active key.
	///
	/// Draws a fresh salt from the OS random number generator, which is why a key made here can
	/// seal. Fails with `KeyRetired` if the active key is not in the active state, with
	/// `UnknownKeyId` if the manager does not know it, with whatever `root_key` fails with, and
	/// with `KeyProvider(RandomSource)` if no salt could be drawn. If the active key keeps
	/// changing while it is looked up, which only a manager that rotates continuously does, it
	/// fails with the retryable `KeyProvider(Unavailable)`.
	pub fn generate(
		key_manager: &dyn KeyManager,
		db_id: DbId,
		suite: CipherSuite,
		file_kind: FileKind,
		file_id: u64,
	) -> Result<Self, EncryptionError> {
		let (key_id, root) = active_root(key_manager)?;
		let salt = fresh_salt()?;
		let identity = FileIdentity::new(suite, file_kind, key_id, file_id, db_id);
		Self::derive(&root, salt, identity, true)
	}

	/// The key of an existing file, from the identity and salt its header records, which can
	/// open the file but not seal anything.
	///
	/// Fails with `UnknownKeyId` or `KeyRetired` if the key the file names cannot be used to
	/// read, with `MalformedHeader` for an all-zero salt, and with whatever `root_key` fails
	/// with. A key that was derived from a header that does not belong to the file is not
	/// detected here: that is what authenticating the header is for.
	pub fn for_reading(
		key_manager: &dyn KeyManager,
		identity: FileIdentity,
		salt: [u8; SALT_LEN],
	) -> Result<Self, EncryptionError> {
		if salt.iter().all(|&byte| byte == 0) {
			return Err(EncryptionError::MalformedHeader);
		}
		match key_manager.key_state(identity.key_id) {
			KeyState::Active | KeyState::DecryptOnly => {}
			KeyState::Retired => return Err(EncryptionError::KeyRetired),
			KeyState::Unknown => return Err(EncryptionError::UnknownKeyId),
		}
		let root = key_manager.root_key(identity.key_id)?;
		Self::derive(&root, salt, identity, false)
	}

	/// The identity the key was derived for.
	pub const fn identity(&self) -> FileIdentity {
		self.identity
	}

	/// The salt the key was derived with, which goes into the file header.
	pub const fn salt(&self) -> &[u8; SALT_LEN] {
		&self.salt
	}

	/// Whether a cipher made from this key may seal.
	pub const fn can_seal(&self) -> bool {
		self.can_seal
	}

	/// Splits the key for `FileCipher::new`, which is the only thing allowed to use it.
	pub(super) fn into_parts(self) -> (FileIdentity, Zeroizing<[u8; FILE_KEY_LEN]>, bool) {
		(self.identity, self.dek, self.can_seal)
	}

	/// Hands out the key that authenticates the file header, once. A second request fails with
	/// `PositionReuse`: the header has a single nonce slot, so a second message under the same key
	/// would repeat the nonce and break the authenticity of both tags.
	pub(super) fn take_header_key(
		&mut self,
	) -> Result<Zeroizing<[u8; FILE_KEY_LEN]>, EncryptionError> {
		self.header_key.take().ok_or(EncryptionError::PositionReuse)
	}

	fn derive(
		root: &[u8; ROOT_KEY_LEN],
		salt: [u8; SALT_LEN],
		identity: FileIdentity,
		can_seal: bool,
	) -> Result<Self, EncryptionError> {
		let hkdf = Hkdf::<Sha256>::new(Some(&salt), root);
		let dek = expand(&hkdf, DEK_LABEL, &identity)?;
		let header_key = expand(&hkdf, HDR_LABEL, &identity)?;
		Ok(Self {
			identity,
			salt,
			dek,
			header_key: Some(header_key),
			can_seal,
		})
	}

	                                                                                         
	            
	                              
                            
                       
                         
                 
            
                                                       
  

	                                                                  
	            
	                                                                        
                                           
  

	                                                                                   
	            
	                                                         
           
  
}

/// The active key id and its root, read from the manager.
///
/// The manager answers `active_key_id`, `key_state` and `root_key` separately, so a rotation can
/// land between them: the id that was active a moment ago is decrypt-only by the time its state is
/// read. That is not a retired key, and failing the commit that happened to start a file at that
/// moment would turn an ordinary rotation into an error that is not retryable. A refusal is
/// therefore taken at its word only if the active key is still the one that was asked about;
/// otherwise the lookup starts again, a few times.
fn active_root(
	key_manager: &dyn KeyManager,
) -> Result<(u32, Zeroizing<[u8; ROOT_KEY_LEN]>), EncryptionError> {
	for _ in 0..ACTIVE_KEY_ATTEMPTS {
		let key_id = key_manager.active_key_id();
		let outcome = match key_manager.key_state(key_id) {
			KeyState::Active => key_manager.root_key(key_id),
			KeyState::DecryptOnly | KeyState::Retired => Err(EncryptionError::KeyRetired),
			KeyState::Unknown => Err(EncryptionError::UnknownKeyId),
		};
		match outcome {
			Ok(root) => return Ok((key_id, root)),
			Err(EncryptionError::KeyRetired | EncryptionError::UnknownKeyId)
				if key_manager.active_key_id() != key_id => {}
			Err(err) => return Err(err),
		}
	}
	Err(EncryptionError::KeyProvider(KeyProviderFailure::Unavailable))
}

/// One 32 byte key out of the extraction, for `label`.
fn expand(
	hkdf: &Hkdf<Sha256>,
	label: &[u8],
	identity: &FileIdentity,
) -> Result<Zeroizing<[u8; FILE_KEY_LEN]>, EncryptionError> {
	let mut key = Zeroizing::new([0u8; FILE_KEY_LEN]);
	// Expanding to 32 bytes is far below the 255 blocks HKDF allows, so this does not fail; it is
	// an error rather than a panic because nothing derived from a failed expansion may be used.
	hkdf.expand(&info(label, identity), &mut *key)
		.map_err(|_| EncryptionError::InvalidInput("the file key could not be derived"))?;
	Ok(key)
}

/// The HKDF `info` input: `label || suite(1) || file_kind(1) || key_id(4, BE) || file_id(8, BE) ||
/// db_id(16)`.
fn info(label: &[u8], identity: &FileIdentity) -> Vec<u8> {
	let mut info = Vec::with_capacity(INFO_LEN);
	info.extend_from_slice(label);
	info.push(identity.suite.id());
	info.push(identity.file_kind.id());
	info.extend_from_slice(&identity.key_id.to_be_bytes());
	info.extend_from_slice(&identity.file_id.to_be_bytes());
	info.extend_from_slice(identity.db_id.as_bytes());
	info
}

            
           
                               
                                              

              
                                                 
                                    

                                   
                                     
                
                          
                     
          
   
      
   

                               
                                 
                
                      
                            
          
   
      
   

                     
                                                           
  

                                  
                                                                                             
  

                                  
                    
                                  
                 
               
                         
           
   
  

                                 
                                                    
  

        
                                                                   
                                                                                      
                                                       
                                                      
                                            
                                                        
                                                                                
                                                                  
                                                       
                                       
                           
  

                                                                                    
                                                                               
                                                                                           
                    
        
                                                                
                                                                    
             
                          
                                                                     
    
                                                                    
             
                          
                                                                     
    
  

                                                                                              
                    
        
                                                                  
                                                                    
             
                                          
                                                                     
    
                                                                    
             
                                          
                                                                     
    
                                                            
                                                                 
                                                                 
  

        
                                        
                                                                          
                                                    
                                                        
                                               
                                                                                 
                                  
             
                      
                                                                           
    
  

        
                                                                             
                                                                                      
                        
                                          
                    
                  
                 
                                          
        
     
                 
                              
        
     
                 
              
        
     
                 
                            
        
     
                 
                                      
        
     
    
                                                        
                                                                                     
                                                                            
   
                      
               
                                                                                   
                      
                
                                                                                   
                                              
                                                                                    
  

                                                                                     
                                             
                      
              
  

                                   
                                  
              
   

                                                 
                   
   

                                                                                              
                                           
   
  

        
                                                                           
                         
             
    
                                
                     
                                                                                   
            
                                                                                       
                                                               
                                                                    
   
                                                                                          
                                                        
                                     
                         
        
                                                                           
        
    
                                     
                         
        
                                                                           
        
    
                                                     
  

        
                                                      
                                                         
             
                                                                                      
              
                                                                                      
                                          
                                             
                                                 
                                         
                                          
                                              
  

        
                                                
                                                         
                                               
                                        
                                                                           
                                     
    
                                        
                                   
                                        

                                                                           
                         
                             
                                   
     
    

                                                  
          
    

               
          
                 
                                                                
                                            
    
   
             
                                                        
                              
    
                                                                                            
                                                                                              
  

                                                                                              
                                                                                                 
                          
                   
  

                                       
                                  
                                                      
     
           
     
    
   

                                                
                   
                    
           
                         
    
   

                                                                                             
                                                   
   
  

        
                                                                            
                             
                            
    
           
                                                                                      
                                       
                          
  

                                                                                               
                        
                   
  

                                     
                                  
                                            
   

                                                 
                        
   

                                                                                              
                                           
   
  

        
                                                                         
                           
                            
    
           
                                                                                          
                                                                                 
                              
                                                                 
                                                                             
  

        
                                                                        
                                                         
              
                                                                                      
              
                                                                                     
                                                           
                                                   
                                           
                             
                              
  

        
                                               
                                                         
                                               
                            
                                               
                
                                                                                         

                                   
                                                        
             
                                                             
                              
    
             
                                                             
                                
    
             
                                                                      
                                   
    
  

        
                                         
                                                                      
                                  
                                                         
                                                         
                                                                   
                                               
   
  
 
