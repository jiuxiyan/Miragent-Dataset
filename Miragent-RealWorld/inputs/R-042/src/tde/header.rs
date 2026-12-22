//! The cleartext header of an encrypted file.
//!
//! Every encrypted file starts its encrypted part with this header (in an SSTable, a value-log
//! file and the manifest it is the first thing in the file; the WAL carries it in its segment
//! header record). It names the suite, the key id, the file and the database, and carries the
//! salt the file key was derived with. Nothing in it is secret.
//!
//! # Layout
//!
//! 92 bytes, all integers big-endian, identical on every platform:
//!
           
                       
                            
                   
                       
                         
                 
                                                
                         
                      
                  
               
              
                                       
       
//!
//! The wrapped key length is for a later mode in which a key service wraps the file key and the
//! wrapped key follows the header. Version 1 has none, so a header with a non-zero length is
//! refused as `UnsupportedVersion` instead of being read as if the key were derived. The same goes
//! for a file kind this build does not know and for reserved bytes that are not zero: the CRC
//! matched, so they were written on purpose by a later format, and must not be counted as bit rot.
//!
//! # Authentication
//!
//! The tag is an AEAD seal of no plaintext under a key made only for the header, with bytes 0..72
//! and any `covered` bytes the file adds as the associated data. `covered` is how a file's own
//! header fields, which are not part of this one, are authenticated too. The tag therefore never
//! uses one of the data key's nonces.
//!
//! The CRC tells media corruption from a wrong key. A header whose CRC does not match is
//! `MalformedHeader`; one whose CRC matches but whose tag does not is `WrongKey`, since whoever
//! rewrote a field and fixed the CRC did not have the key, and a reader holding the wrong key
//! sees the same thing.

use super::cipher::{open_header_tag, seal_header_tag, TAG_LEN};
use super::identity::{DbId, FileIdentity, FileKind, DB_ID_LEN};
use super::kdf::FileKey;
use super::random::SALT_LEN;
use super::suite::CipherSuite;
use crate::error::EncryptionError;

/// The first four bytes of an encrypted file's header.
pub const HEADER_MAGIC: [u8; 4] = *b"SKTD";

/// The only format version this build reads and writes.
pub const HEADER_VERSION: u8 = 1;

/// Length in bytes of the header.
pub const HEADER_LEN: usize = 92;

/// Length of the fields before the tag, which the tag authenticates.
const FIELDS_LEN: usize = 72;

/// Offset of the CRC, which covers everything before it.
const CRC_OFFSET: usize = FIELDS_LEN + TAG_LEN;

const _: () = assert!(CRC_OFFSET + 4 == HEADER_LEN);
const _: () = assert!(FIELDS_LEN == 4 + 1 + 1 + 1 + 1 + 4 + 2 + 2 + DB_ID_LEN + 8 + SALT_LEN);

/// The decoded header of an encrypted file.
///
/// What `decode` returns is only well formed, not authentic: nothing in it can be trusted until
/// `verify` has checked the tag, which `EncryptionContext::open_file` does.
#[derive(Debug, Clone, PartialEq, Eq)]
#[non_exhaustive]
pub struct CryptoHeader {
	/// The suite, kind, key id, file id and database the file belongs to.
	pub identity: FileIdentity,
	/// The salt the file key was derived with.
	pub salt: [u8; SALT_LEN],
	/// The tag that authenticates the other fields.
	pub tag: [u8; TAG_LEN],
}

impl CryptoHeader {
	/// Whether `bytes` start the way an encrypted file's header does, which is how a reader tells
	/// an encrypted file from a plaintext one. It says nothing about whether the header is valid.
	pub fn has_magic(bytes: &[u8]) -> bool {
		bytes.starts_with(&HEADER_MAGIC)
	}

	/// Makes the header of a file whose key was just generated, spending the key's header key.
	///
	/// `covered` is whatever else the file wants authenticated along with the header, such as the
	/// fields of its own header; it is not stored here, and `verify` needs the same bytes. It has
	/// no checksum of its own in this header, so damage in those bytes is reported by `verify` as
	/// `WrongKey`: a file whose own header can rot must check the checksum of that header before
	/// calling `verify`, so that bit rot is not mistaken for a wrong key.
	///
	/// Fails with `InvalidInput` for a key made for an existing file, and with `PositionReuse`
	/// if the key's header key was already used.
	pub fn seal(key: &mut FileKey, covered: &[u8]) -> Result<Self, EncryptionError> {
		if !key.can_seal() {
			return Err(EncryptionError::InvalidInput(
				"a key made for an existing file cannot make a header",
			));
		}
		let identity = key.identity();
		let salt = *key.salt();
		let fields = encode_fields(&identity, &salt);
		let header_key = key.take_header_key()?;
		let tag = seal_header_tag(identity.suite, &header_key, &authenticated(&fields, covered))?;
		Ok(Self {
			identity,
			salt,
			tag,
		})
	}

	/// The bytes of the header, with the CRC.
	pub fn encode(&self) -> [u8; HEADER_LEN] {
		let mut out = [0u8; HEADER_LEN];
		out[..FIELDS_LEN].copy_from_slice(&encode_fields(&self.identity, &self.salt));
		out[FIELDS_LEN..CRC_OFFSET].copy_from_slice(&self.tag);
		let crc = crc32fast::hash(&out[..CRC_OFFSET]);
		out[CRC_OFFSET..].copy_from_slice(&crc.to_be_bytes());
		out
	}

	/// Reads a header from the start of `bytes`, ignoring whatever follows it.
	///
	/// Checks, in this order: the magic and a supported version (`UnsupportedVersion`, decided
	/// before anything else so that a later version may lay out the rest differently), the length
	/// and the CRC (`MalformedHeader`, media corruption), then a supported suite
	/// (`UnsupportedSuite`), and a known file kind, zero reserved bytes and a zero wrapped key
	/// length, each of which is `UnsupportedVersion`: the CRC matched, so the header was written
	/// that way, by a later version of the format that uses what version 1 leaves unused, and it
	/// is no sign of media corruption. A zero salt is `MalformedHeader`. It never indexes past the
	/// input.
	pub fn decode(bytes: &[u8]) -> Result<Self, EncryptionError> {
		let mut start = Cursor(bytes);
		if start.take::<4>()? != HEADER_MAGIC {
			return Err(EncryptionError::MalformedHeader);
		}
		if start.take::<1>()? != [HEADER_VERSION] {
			return Err(EncryptionError::UnsupportedVersion);
		}

		let header = bytes.first_chunk::<HEADER_LEN>().ok_or(EncryptionError::MalformedHeader)?;
		let (covered, crc) =
			header.split_last_chunk::<4>().ok_or(EncryptionError::MalformedHeader)?;
		if crc32fast::hash(covered).to_be_bytes() != *crc {
			return Err(EncryptionError::MalformedHeader);
		}

		let mut fields = Cursor(covered);
		fields.take::<4>()?; // magic, checked
		fields.take::<1>()?; // version, checked
		let suite = CipherSuite::from_id(fields.take::<1>()?[0])?;
		let file_kind = FileKind::from_id(fields.take::<1>()?[0])
			.map_err(|_| EncryptionError::UnsupportedVersion)?;
		if fields.take::<1>()? != [0] {
			return Err(EncryptionError::UnsupportedVersion);
		}
		let key_id = u32::from_be_bytes(fields.take::<4>()?);
		if fields.take::<2>()? != [0, 0] {
			return Err(EncryptionError::UnsupportedVersion);
		}
		if fields.take::<2>()? != [0, 0] {
			return Err(EncryptionError::UnsupportedVersion);
		}
		let db_id = DbId::from_bytes(fields.take::<DB_ID_LEN>()?);
		let file_id = u64::from_be_bytes(fields.take::<8>()?);
		let salt = fields.take::<SALT_LEN>()?;
		let tag = fields.take::<TAG_LEN>()?;
		if salt.iter().all(|&byte| byte == 0) {
			return Err(EncryptionError::MalformedHeader);
		}
		Ok(Self {
			identity: FileIdentity::new(suite, file_kind, key_id, file_id, db_id),
			salt,
			tag,
		})
	}

	/// Checks the tag with the header key of `key`, which must have been derived from exactly
	/// this header's identity and salt, and spends the header key.
	///
	/// `covered` must be the bytes the header was made with. A tag that does not match is
	/// `WrongKey`: the header is well formed, so the key is not the one the file was written with
	/// or a field was rewritten by someone without it.
	pub fn verify(&self, key: &mut FileKey, covered: &[u8]) -> Result<(), EncryptionError> {
		if key.identity() != self.identity || key.salt() != &self.salt {
			return Err(EncryptionError::InvalidInput("the key was not derived from this header"));
		}
		let fields = encode_fields(&self.identity, &self.salt);
		let header_key = key.take_header_key()?;
		open_header_tag(
			self.identity.suite,
			&header_key,
			&authenticated(&fields, covered),
			&self.tag,
		)
		.map_err(|err| match err {
			EncryptionError::AuthenticationFailed => EncryptionError::WrongKey,
			other => other,
		})
	}
}

/// The bytes before the tag, as they are laid out in the header and authenticated.
fn encode_fields(identity: &FileIdentity, salt: &[u8; SALT_LEN]) -> [u8; FIELDS_LEN] {
	let mut out = [0u8; FIELDS_LEN];
	out[0..4].copy_from_slice(&HEADER_MAGIC);
	out[4] = HEADER_VERSION;
	out[5] = identity.suite.id();
	out[6] = identity.file_kind.id();
	// 7 is reserved.
	out[8..12].copy_from_slice(&identity.key_id.to_be_bytes());
	// 12..14 is the wrapped key length, zero, and 14..16 is reserved.
	out[16..32].copy_from_slice(identity.db_id.as_bytes());
	out[32..40].copy_from_slice(&identity.file_id.to_be_bytes());
	out[40..72].copy_from_slice(salt);
	out
}

/// What the tag authenticates: the header's fields, then whatever the file adds.
fn authenticated(fields: &[u8; FIELDS_LEN], covered: &[u8]) -> Vec<u8> {
	let mut out = Vec::with_capacity(FIELDS_LEN + covered.len());
	out.extend_from_slice(fields);
	out.extend_from_slice(covered);
	out
}

/// Reads fixed-size pieces off the front of a slice without ever indexing.
struct Cursor<'a>(&'a [u8]);

impl Cursor<'_> {
	fn take<const N: usize>(&mut self) -> Result<[u8; N], EncryptionError> {
		let (chunk, rest) =
			self.0.split_first_chunk::<N>().ok_or(EncryptionError::MalformedHeader)?;
		self.0 = rest;
		Ok(*chunk)
	}
}

            
           
              
                                    

                                   
                                     
                
                          
                     
          
   
      
   

                               
                                 
                
                      
                            
          
   
      
   

                     
                                                           
  

                                  
                                                                                             
  

                                  
                    
                                  
                 
               
                         
           
   
  

                                                            
                                                           
  

                                 
                                                    
  

                                                                                              
                                       
                                                                     
                                                  
                                                          
       
  

                                    
                                                                         
  

                                                

                                                                                                
                                                                                                
                                                                                               
                                                                                               
                                                                                            
                                     
                                                                                          
                                                                                   
                                            
                                                                                          
                                                                                   
                                            

        
                                                         
                                                                         
                                         
                                                              

                                                                               
                                         
                                                              
  

        
                                               
                          
                               
                                     
                           
                           
                           
                           
                                          
                                     
                                     
                                                                     
                                                       
                                   
                                                                           
  

        
                                                             
                                                                                    
                                                                               
                                                                 
                               
                                          
                                  

                                                         
                                                 
                                                 
   
  

        
                                                
                                      
                                       
                                                                           
  

        
                                                       
                          
                            
              
                                                      
                                     
                  
     
   
  

        
                                                                
                          
                                            
                                                  
                                                                 
                    
                        
                     
                                           
                                                                                         
              
                                                            
                                    
     
   
  

        
                                                            
                          
                                   
                          
                      
                                                      
                                                                                        
                                                                                   
                                                                     
                                                                        
   
  

        
                                                              
                          
                                                                                       
                             
                    
                         
                          
               
                                             
                                      
                            
      
    
   
  

        
                                                                 
                          
                                                         
                        
                    
                                             
    

                                                                                 
                                 
              
                                           
                                      
                   
     
   
                                                                                         
                                                                                            
                                                                                           
                                                                              
   
                                                                                    
                                                                                            
                                                                                              
                             
              
                                          
                                        
                 
     
   
                              
              
                                        
                                        
                        
     
   
                           
              
                                        
                                        
                              
     
   
                                                                
                                                                                            
                                      
               
                     
             
    
            
  

                                                                                         
                                                                                            
                                                                                        
                                     
  

        
                                                                           
                                                                                    
                                                                                        
                                      
                                                                               

                                                                                        
                                                                                         
                                                                      
                                                                    
                      
                         
                        
                                      
                        
                                                                                  
                              
            
                         
      
                                                             
                                                                                
               
                                                       
                               
                
      
                                                                                   
                                                              
               
                                             
                                      
                
      
    
   
  

        
                                                                    
                                                                                          
                                          
                                                
                          
                                                                              
                       
                                                                                        
   
                                                                                           
                                  
                                        
                                                                                         
  

        
                                                   
                                                                              
                            
                     
                                                                                              
                                                                                      
  

        
                                                           
                                                                              
                                                                                             
                              
                            
                     
                    
                                                              
                                                                    
     
                                                         
                                                                       
                                                  
   
  

        
                                              
                                           
                                                
             
                                                     
                                 
    

                                                                              
                                            
                                           
                                                                                           
  

        
                                                            
                                            
                                                              
                                                                      
                                                      
                                                  
  

        
                                                         
                                                                         
                                                                                   
                                                                  
                                                                             
                                                                  
                                              
    
   
  
 
