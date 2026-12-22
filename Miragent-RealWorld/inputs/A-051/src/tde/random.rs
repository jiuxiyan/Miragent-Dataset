//! Random bytes from the operating system, for salts and database ids.
//!
//! Always `getrandom`, never a userspace generator that could be cloned with a process: a
//! repeated salt under one root key repeats a file key, and with it every nonce.

use crate::error::{EncryptionError, KeyProviderFailure};

/// Length in bytes of the per-file salt.
pub const SALT_LEN: usize = 32;

/// Fills `buf` from the OS random number generator.
///
/// Fails with `KeyProvider(RandomSource)` if the generator fails, and also if it hands back
/// nothing but zeros, which a working generator does not do for a buffer of any useful size and
/// a broken one might. `buf` must not be empty.
pub(super) fn fill_nonzero(buf: &mut [u8]) -> Result<(), EncryptionError> {
	fill_nonzero_with(buf, |bytes| getrandom_04::fill(bytes).map_err(|_| ()))
}

fn fill_nonzero_with(
	buf: &mut [u8],
	fill: impl FnOnce(&mut [u8]) -> Result<(), ()>,
) -> Result<(), EncryptionError> {
	let random_source = EncryptionError::KeyProvider(KeyProviderFailure::RandomSource);
	if fill(buf).is_err() || buf.iter().all(|&byte| byte == 0) {
		return Err(random_source);
	}
	Ok(())
}

/// A fresh, non-zero salt for one file. Every writer draws its own: a retry, a repair, a file
/// that reuses an id after a crash all get a new one, so no two writers share a file key.
pub fn fresh_salt() -> Result<[u8; SALT_LEN], EncryptionError> {
	let mut salt = [0u8; SALT_LEN];
	fill_nonzero(&mut salt)?;
	Ok(salt)
}

            
           
              

                                       
                                                                 

        
                                                                   
                                 
                                                                  
                                 
                               
  

        
                                    
                                 
                                                 
                 
         
    
                
                                 
  

        
                                                      
                                
                                       
                 
                           
         
    
            
                                   
  

        
                                                  
                                    
                                     
                                     
                                      
                                                                          
                            
  
 
