//! Key managers: where root keys come from, and whether each one may still be used.

use std::collections::hash_map::Entry;
use std::collections::HashMap;
use std::fmt;
use std::fs::File;
use std::io::Read;
use std::path::Path;

use parking_lot::RwLock;
use zeroize::{Zeroize, Zeroizing};

use super::KEY_ID_DEFAULT;
use crate::error::{EncryptionError, Error};

/// Length in bytes of a root key.
pub const ROOT_KEY_LEN: usize = 32;

/// What a key id may be used for.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
#[non_exhaustive]
pub enum KeyState {
	/// The key new files are written under. It can also read.
	Active,
	/// The key was active once. Files written under it can still be read, but no new file is
	/// written under it.
	DecryptOnly,
	/// The key was destroyed, so the files written under it can no longer be read.
	Retired,
	/// The manager has never held this key id.
	Unknown,
}

impl KeyState {
	/// Whether files written under a key in this state can be read.
	pub const fn can_read(self) -> bool {
		matches!(self, Self::Active | Self::DecryptOnly)
	}

	/// Whether a new file may be written under a key in this state.
	pub const fn can_write(self) -> bool {
		matches!(self, Self::Active)
	}
}

/// Provider of root keys, one per key id.
///
/// The engine never encrypts with a root key. For every file it draws a fresh random salt and
/// derives a key of its own from the root, the salt and the identity of the file, so a manager
/// cannot cause two files to share a key, however its roots are chosen. What a manager owns is
/// which root belongs to which id and what each id may still be used for.
///
/// # Blocking
///
/// `active_key_id`, `key_state` and `root_key` are called when a WAL segment, a value-log file
/// or an SSTable is started, which is on the commit path, so they must answer from memory and
/// never wait for a network or a disk. A manager that fetches its roots from a provider does
/// that in [`prepare`](Self::prepare), which the engine calls when a database is opened and
/// again when the set of key ids in use changes, and serves `root_key` from the cache that
/// `prepare` filled. A `root_key` call for an id that was not prepared answers
/// `EncryptionError::KeyProvider(KeyProviderFailure::Unavailable)`, which fails that one
/// operation and may be retried; it never stops the database.
///
/// # Stability
///
/// The root returned for an id must be the same bytes for as long as the id exists. A manager
/// that changes the bytes behind an id makes every file written under it unreadable.
pub trait KeyManager: Send + Sync {
	/// The key id new files are written under.
	fn active_key_id(&self) -> u32;

	/// What `key_id` may be used for. An id the manager has never held is
	/// [`KeyState::Unknown`].
	fn key_state(&self, key_id: u32) -> KeyState;

	/// The root key for `key_id`, as a copy that is wiped when dropped.
	///
	/// Fails with `UnknownKeyId` for an id the manager has never held and `KeyRetired` for one
	/// whose key was destroyed. Must not block, see the trait documentation.
	fn root_key(&self, key_id: u32) -> Result<Zeroizing<[u8; ROOT_KEY_LEN]>, EncryptionError>;

	/// Makes the roots of `key_ids` available to `root_key`, doing whatever slow work that takes.
	///
	/// The default checks that each id is usable and that its root can be read, which is all an
	/// in-memory manager needs. A manager backed by a provider overrides it to fetch and cache
	/// the roots, and to report ids the provider does not know.
	fn prepare(&self, key_ids: &[u32]) -> Result<(), EncryptionError> {
		for &key_id in key_ids {
			match self.key_state(key_id) {
				KeyState::Active | KeyState::DecryptOnly => {}
				KeyState::Retired => return Err(EncryptionError::KeyRetired),
				KeyState::Unknown => return Err(EncryptionError::UnknownKeyId),
			}
			self.root_key(key_id)?;
		}
		Ok(())
	}
}

/// One key id of a [`SoftwareKeyManager`].
struct Slot {
	state: KeyState,
	/// The only copy of the root the manager owns, `None` once the key is retired. Boxed so that
	/// the map growing never copies the bytes to a place that is then freed without being wiped.
	root: Option<Box<Zeroizing<[u8; ROOT_KEY_LEN]>>>,
}

impl Slot {
	fn new(state: KeyState, root: &[u8; ROOT_KEY_LEN]) -> Self {
		let mut owned = Box::new(Zeroizing::new([0u8; ROOT_KEY_LEN]));
		owned.copy_from_slice(root);
		Self {
			state,
			root: Some(owned),
		}
	}
}

struct Inner {
	active: u32,
	keys: HashMap<u32, Slot>,
}

/// The longest a key file may be, read or not: a key in hex, with room for the line ending that
/// an editor adds. A longer file is not a key file, and is refused without being read to its end.
pub const KEY_FILE_MAX_LEN: usize = 256;

/// In-memory key manager with key rotation: the reference implementation of [`KeyManager`], for
/// tests and for simple deployments.
///
/// It keeps every root it is given in memory, so whoever runs it has to bring the keys from
/// somewhere ([`from_key_file`](Self::from_key_file) reads one from a file, which is what the
/// command line tool does) and has to protect that place. A deployment that keeps its roots in a
/// key management service implements [`KeyManager`] over it instead: the trait is the interface
/// of the engine, and this type is what a test or a small deployment uses in its place.
///
/// Roots are held in memory that is wiped when a key is retired or the manager is dropped. They
/// are never part of `Debug` output, which says which key ids exist and what each may be used
/// for, and nothing more.
///
/// A key is not recoverable from the database: whoever loses every copy of the root that a
/// database was created with has lost the database.
pub struct SoftwareKeyManager {
	inner: RwLock<Inner>,
}

// Written by hand because a derived `Debug` prints the key bytes, which then end up in logs
// and panic messages.
impl fmt::Debug for SoftwareKeyManager {
	fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
		let inner = self.inner.read();
		let mut keys: Vec<(u32, KeyState)> =
			inner.keys.iter().map(|(id, slot)| (*id, slot.state)).collect();
		keys.sort_unstable_by_key(|(id, _)| *id);
		f.debug_struct("SoftwareKeyManager")
			.field("active_key_id", &inner.active)
			.field("keys", &keys)
			.finish_non_exhaustive()
	}
}

impl SoftwareKeyManager {
	/// Creates a manager whose only key is `initial_key`, under key id [`KEY_ID_DEFAULT`], active.
	///
	/// The array is passed by value, so the caller's own copy is theirs to wipe.
	pub fn new(mut initial_key: [u8; ROOT_KEY_LEN]) -> Self {
		let mut keys = HashMap::new();
		keys.insert(KEY_ID_DEFAULT, Slot::new(KeyState::Active, &initial_key));
		initial_key.zeroize();
		Self {
			inner: RwLock::new(Inner {
				active: KEY_ID_DEFAULT,
				keys,
			}),
		}
	}

	/// Creates a manager from a key that is written down: 32 raw bytes, or 64 hex digits that may
	/// be surrounded by white space, such as the line ending of a text file. Its only key is that
	/// key, under key id [`KEY_ID_DEFAULT`], active.
	///
	/// Exactly 32 bytes are taken as they are, whatever they are, so a key may end in a byte that
	/// is a space. The one thing refused among them is 32 hex digits: a hex key that is half the
	/// length of a root key is much more likely a mistake than a root key made of digits, and
	/// accepting it would give a database a key of 128 bits at the most. Anything else, in length
	/// or in content, is `EncryptionError::InvalidInput`, and no error ever repeats what it was
	/// given.
	pub fn from_key_bytes(bytes: &[u8]) -> Result<Self, EncryptionError> {
		decode_key(bytes).map(|key| Self::new(*key))
	}

	/// Creates a manager from a key in hex, 64 digits in either case, which may be surrounded by
	/// white space. Its only key is that key, under key id [`KEY_ID_DEFAULT`], active.
	pub fn from_hex(hex: &str) -> Result<Self, EncryptionError> {
		decode_hex(hex.as_bytes()).map(|key| Self::new(*key))
	}

	/// Creates a manager from the key in the file at `path`, see
	/// [`from_key_bytes`](Self::from_key_bytes) for what it may hold.
	///
	/// Where the file system has permissions of the Unix kind, a file that every user can read or
	/// write is refused: a key that is protected by being stored must at least not be given to
	/// everyone. A file that only the owner and a group can reach is accepted, since sharing a key
	/// between the processes of one group is how a service is usually deployed. The file is
	/// opened once and everything is decided from what was opened, and at most
	/// [`KEY_FILE_MAX_LEN`] bytes of it are read, into memory that is wiped. A file that is not a
	/// regular file, such as a directory or a named pipe, is refused before it is opened, so
	/// that a pipe is not waited for. A link is the file that it leads to.
	///
	/// Fails with `Error::Io` if the file cannot be read, `Error::InvalidArgument` if it is not a
	/// regular file or can be reached by every user, and `Error::Encryption` with
	/// `InvalidInput` if what it holds is not a key. None of the messages holds a byte of the
	/// file.
	pub fn from_key_file(path: impl AsRef<Path>) -> crate::error::Result<Self> {
		read_key_file(path.as_ref(), true).map(|key| Self::new(*key))
	}

	/// Like [`from_key_file`](Self::from_key_file), but without the check of who can reach the
	/// file, for a file system whose permissions say nothing about that, or for a key that is
	/// protected in another way.
	pub fn from_key_file_ignoring_permissions(
		path: impl AsRef<Path>,
	) -> crate::error::Result<Self> {
		read_key_file(path.as_ref(), false).map(|key| Self::new(*key))
	}

	/// Adds a key under `key_id`, decrypt-only until `set_active_key_id` makes it active.
	///
	/// An id is registered once for good: adding one that exists, retired or not, is refused,
	/// because the bytes behind an id must never change.
	pub fn add_key(&self, key_id: u32, mut key: [u8; ROOT_KEY_LEN]) -> Result<(), EncryptionError> {
		let result = match self.inner.write().keys.entry(key_id) {
			Entry::Occupied(_) => {
				Err(EncryptionError::InvalidInput("the key id is already registered"))
			}
			Entry::Vacant(vacant) => {
				vacant.insert(Slot::new(KeyState::DecryptOnly, &key));
				Ok(())
			}
		};
		key.zeroize();
		result
	}

	/// Makes `key_id` the key new files are written under. The key that was active becomes
	/// decrypt-only.
	pub fn set_active_key_id(&self, key_id: u32) -> Result<(), EncryptionError> {
		let mut inner = self.inner.write();
		match inner.keys.get(&key_id).map(|slot| slot.state) {
			None => return Err(EncryptionError::UnknownKeyId),
			Some(KeyState::Retired) => return Err(EncryptionError::KeyRetired),
			Some(_) => {}
		}
		let previous = inner.active;
		if previous != key_id {
			if let Some(slot) = inner.keys.get_mut(&previous) {
				if slot.state == KeyState::Active {
					slot.state = KeyState::DecryptOnly;
				}
			}
		}
		if let Some(slot) = inner.keys.get_mut(&key_id) {
			slot.state = KeyState::Active;
		}
		inner.active = key_id;
		Ok(())
	}

	/// Destroys the key under `key_id`: its root is wiped and dropped, and every file written
	/// under it becomes unreadable. Retiring a retired key does nothing. The active key cannot
	/// be retired.
	pub fn retire_key(&self, key_id: u32) -> Result<(), EncryptionError> {
		let mut inner = self.inner.write();
		if inner.active == key_id {
			return Err(EncryptionError::InvalidInput("the active key cannot be retired"));
		}
		let slot = inner.keys.get_mut(&key_id).ok_or(EncryptionError::UnknownKeyId)?;
		slot.state = KeyState::Retired;
		// Dropping the box wipes the root.
		slot.root = None;
		Ok(())
	}

	                                                        
	            
	                                           
                                                                             
  
}

/// The value of a hex digit, in either case.
const fn hex_digit(digit: u8) -> Option<u8> {
	match digit {
		b'0'..=b'9' => Some(digit - b'0'),
		b'a'..=b'f' => Some(digit - b'a' + 10),
		b'A'..=b'F' => Some(digit - b'A' + 10),
		_ => None,
	}
}

/// A root key written as 64 hex digits, which may be surrounded by white space.
fn decode_hex(text: &[u8]) -> Result<Zeroizing<[u8; ROOT_KEY_LEN]>, EncryptionError> {
	let text = text.trim_ascii();
	if text.len() != 2 * ROOT_KEY_LEN {
		return Err(EncryptionError::InvalidInput(
			"a root key is 64 hex digits, or 32 raw bytes in a file",
		));
	}
	let mut key = Zeroizing::new([0u8; ROOT_KEY_LEN]);
	for (byte, digits) in key.iter_mut().zip(text.chunks_exact(2)) {
		let &[high, low] = digits else {
			return Err(EncryptionError::InvalidInput("a root key is 64 hex digits"));
		};
		let (Some(high), Some(low)) = (hex_digit(high), hex_digit(low)) else {
			return Err(EncryptionError::InvalidInput(
				"the key has 64 characters, and not all of them are hex digits",
			));
		};
		*byte = (high << 4) | low;
	}
	Ok(key)
}

/// A root key written as 32 raw bytes, or as 64 hex digits. The length decides which: nothing
/// is trimmed from 32 bytes, so a raw key may end in a byte that is white space.
fn decode_key(input: &[u8]) -> Result<Zeroizing<[u8; ROOT_KEY_LEN]>, EncryptionError> {
	if let Ok(raw) = <&[u8; ROOT_KEY_LEN]>::try_from(input) {
		if raw.iter().all(u8::is_ascii_hexdigit) {
			return Err(EncryptionError::InvalidInput(
				"32 hex digits are a key of 128 bits: a root key is 32 raw bytes or 64 hex digits",
			));
		}
		return Ok(Zeroizing::new(*raw));
	}
	decode_hex(input)
}

fn not_a_regular_file(path: &Path) -> Error {
	Error::InvalidArgument(format!("the key file {} is not a regular file", path.display()))
}

/// Reads the key file at `path`, see `SoftwareKeyManager::from_key_file`.
fn read_key_file(
	path: &Path,
	check_permissions: bool,
) -> crate::error::Result<Zeroizing<[u8; ROOT_KEY_LEN]>> {
	// What the name leads to is looked at before it is opened, because opening a named pipe waits
	// for whoever writes to it, and a path that was given as a key file must not stop a tool for
	// good. This is no decision: it can be wrong a moment later, and what is opened is judged
	// again below.
	if !std::fs::metadata(path)?.is_file() {
		return Err(not_a_regular_file(path));
	}
	let file = File::open(path)?;
	// Everything below is decided from what was opened, not from the name, which can be pointed
	// at another file between two calls.
	let metadata = file.metadata()?;
	if !metadata.is_file() {
		return Err(not_a_regular_file(path));
	}
	#[cfg(unix)]
	if check_permissions {
		use std::os::unix::fs::PermissionsExt;

		let mode = metadata.permissions().mode() & 0o777;
		if mode & 0o007 != 0 {
			return Err(Error::InvalidArgument(format!(
				"the key file {} can be reached by every user (mode {mode:04o}): restrict it to \
				 its owner, for instance with chmod 600, or choose to accept it as it is",
				path.display()
			)));
		}
	}
	#[cfg(not(unix))]
	let _ = check_permissions;
	if metadata.len() > KEY_FILE_MAX_LEN as u64 {
		return Err(Error::InvalidArgument(format!(
			"the key file {} is longer than a key file can be ({KEY_FILE_MAX_LEN} bytes)",
			path.display()
		)));
	}

	// One allocation that never grows, so that no copy of the key is left behind in memory that
	// was freed without being wiped, and one byte more than a key file can be, to find out that
	// a file grew after its size was read.
	let mut contents = Zeroizing::new(Vec::with_capacity(KEY_FILE_MAX_LEN + 1));
	file.take(KEY_FILE_MAX_LEN as u64 + 1).read_to_end(&mut contents)?;
	if contents.len() > KEY_FILE_MAX_LEN {
		return Err(Error::InvalidArgument(format!(
			"the key file {} is longer than a key file can be ({KEY_FILE_MAX_LEN} bytes)",
			path.display()
		)));
	}
	Ok(decode_key(&contents)?)
}

impl KeyManager for SoftwareKeyManager {
	fn active_key_id(&self) -> u32 {
		self.inner.read().active
	}

	fn key_state(&self, key_id: u32) -> KeyState {
		self.inner.read().keys.get(&key_id).map_or(KeyState::Unknown, |slot| slot.state)
	}

	fn root_key(&self, key_id: u32) -> Result<Zeroizing<[u8; ROOT_KEY_LEN]>, EncryptionError> {
		let inner = self.inner.read();
		let slot = inner.keys.get(&key_id).ok_or(EncryptionError::UnknownKeyId)?;
		let root = slot.root.as_ref().ok_or(EncryptionError::KeyRetired)?;
		let mut copy = Zeroizing::new([0u8; ROOT_KEY_LEN]);
		copy.copy_from_slice(&***root);
		Ok(copy)
	}
}

            
           
              
                                      
                                                                          

                                                        
                                                        
                                                        

        
                                                             
                                          
                                                 
                                                             
                                                           
                                                 
                                                                         
  

        
                                                                    
                                          
                                
                                                                       
                                    
                                                     

                                   
                                    
                                                     
                                                
                                              
                                              

                                                        
                                   
                                                
                                             
                                   
                                                
                                                     
  

        
                                            
                                          
                                              
                                                                      
                                              
                                              

                                
                            
                                              
                                                                      
                                                 
  

        
                                                                  
                                          
                                
                            

                                                                                  
                                                                                
                                                    
                                    
                                                

                                          
                                                                      
                                                                           
  

        
                                                       
                                          
                                
                            

                            
                                                                        
                                                 
                                                                       
                                                                 
                            
                            
                                              
  

        
                                                                   
                                          
                                
                                
                            

                           
                               
                                                                               
                                                                                 
  

                                                                                         
                                                                                             
                                                                                    
                         
                                           
                                                             
  

                                      
                                  
    
   

                                                
                 
                          
                                                                 
                           
    
   

                                                                                             
             
           
                 
             
                                                                         
   

                                                                     
                          
                                                                             
                                                              
    
         
   
  

        
                                                                  
                                                          
                                                   
                                      
     

                                                                                         
                                         
                                                                                  
                               

                            
                                              
                                                      
                                                                           
                            
                                              
  

        
                                                                     
                            
                                                   
                                      
    
                                                                                        
                                     
                                      
                                                 
                                         
                            
                                   
                                                                                  
  

                                                                             
                                                

                                         
                                  
                         
   

                                                
                           
   

                                                                                             
                          
   
  

        
                                      
                                                                       
                                                                                  
                                                                           
                                                                           
  

        
                                                  
                                                   
                                       
                                           
                                               
                                                       
  

        
                                             
                                                                                           
                                                              
                                                                         
                                                                         
                                                                         
                                         
                               
                               
                                   
                            

                                  
                                  
                                   
                                                       
                                                       
   

                                                                             
                                                                 
          
                                                                           
                  
    
  

                                                                                              
                                                                         
                                         
                                         
  

                                                                                              
                              
                                                                     

                                                            
                                       
  

        
                                                             
                          
                                                              
                                 
                                                  
                                                              

                                     
           
               
                  
                   
                           
            
      
     
     
              
               
                               
                                  
         
                                  
                                    
                                       
    
                     
                                                                                 
                                                     
                                                               
                                                   
   
  

        
                                                                                 
                              
                
                                
                                                             
                                
  

        
                                                                               
                            
                          
                                                               
                                                
                                                
                                         
                           
                                          
                                    
                                                    
                                                
                                                 
                                                                                      
    
                                        
                                                          
     
                                                               
                                                                                 
    
                              
                                                                         
                                                                               
                                        
                                          
                                                           
   

                                                                            
                                            
                                                                 
                                                                               
   
  

        
                                                         
                                                                  
                          
                                        
                                         
                                         
                                                         
  

                                    
                
              
                         

                        

               

                                                                              
                                                                           
                                    
                                    
                         
       
   

              
                                       
                                         

                                                                        
   

                   
                                          

         
                                               
                                     
                           
                                                 
                                                                                      
                             
                                                              
                                                        
                                                                                   
                                                        
    
   

              
         
                                                                              
                                     
                           
                                                    
              
                                                                                  
             
                                                                                
                                                     
                                                                    
      
                                                                       
                                                                                       
                                                                                   

                          
                                                                                    
                                                   
    

                                                                           
                                                    
              
                                                                                     
                                                               
                                                   
    
   

         
                                                                    
                                     

                                                                                
                  
                                                                            
                                                            
    

               
    
                                                                                      
                                                     
                                                     
      
                                                                 
    

                         
                                  
                                                                         
                                                                 
      
                                                     
                                                                        
            
                                                                        
                      
      
    
   

                                                                                           
                                                                                        
              
         
                                                   
                                     
                                          
                                                                                
                                                    
                          

                                                                           
                                                    
                                                    
     
                                                                
                                                                          
                                                        
                                                                
   

         
                                                          
                                     
                           

                                                                                      
                                  
                                                              
                                               
                                                             
                                                              
                                 

                           
                                                            
                                                                                      
                                                    
                                                    
     
                                                                           
                                                                   
   
  
 
