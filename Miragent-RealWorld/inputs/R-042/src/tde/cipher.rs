//! Sealing and opening the blocks of one file.
//!
//! Every block is an AEAD message sealed in place with a detached 16 byte tag. What the block
//! is bound to is not stored with it: the reader rebuilds it from the file header and from the
//! block's position, so a block that is moved, replayed or reinterpreted fails to open.
//!
//! # Associated data
//!
//! 48 bytes, all integers big-endian, rebuilt by [`BlockContext::aad`]:
//!
           
                            
                   
                       
                        
                 
                  
                      
                   
                                  
                         
       
//!
//! The compression byte sits outside the sealed bytes in an SSTable block, so it is part of
//! the associated data: flipping it would otherwise make a reader decompress sealed plaintext
//! with the wrong algorithm.
//!
//! # Nonces
//!
//! The nonce is a function of the block's position alone, and the position is a *slot* that
//! is used at most once per file key:
//!
//! - AES-256-GCM, 96 bits: `00 00 00 00 || position (8 bytes, BE)`.
//! - XChaCha20-Poly1305, 192 bits: `00 .. 00 (16 bytes) || position (8 bytes, BE)`.
//!
//! The zero bytes are reserved. What a position means depends on the file: the byte offset of
//! the sealed unit in an SSTable, the byte offset of the entry in a value-log file, the logical
//! record index (from 1) in a WAL segment, and 0 for the manifest, which is sealed once per file
//! key.
//!
//! A (key, nonce) pair therefore cannot repeat, for three reasons that do not depend on each
//! other's details:
//!
//! 1. The file key is unique per writer: it is derived from a 256 bit salt drawn from the OS
//!    generator by the writer and from the file's identity, so two writers never share one.
//! 2. Within a key the nonce is injective in the position, since the position is written whole into
//!    a fixed-width field, and no other field of the nonce varies.
//! 3. [`FileCipher`] refuses to seal at a position that is not strictly after the last one it
//!    sealed, so one cipher never uses a position twice, even from several threads, and a seal that
//!    fails after claiming its position keeps the claim.
//!
//! Only a cipher made from a freshly generated key can seal, so a second cipher over the same
//! key, which would start a second sequence of positions, cannot exist.

use std::fmt;
use std::sync::atomic::{AtomicU64, Ordering};

use aes_gcm::aead::{Nonce, Tag};
use aes_gcm::{AeadInOut, Aes256Gcm, KeyInit};
use chacha20poly1305::XChaCha20Poly1305;

use super::identity::{FileIdentity, FileKind};
use super::kdf::{FileKey, FILE_KEY_LEN};
use super::suite::CipherSuite;
use crate::error::EncryptionError;

/// Length in bytes of the authentication tag every suite appends to a sealed block.
pub const TAG_LEN: usize = 16;

/// Length in bytes of the associated data every block is bound to.
pub const AAD_LEN: usize = 48;

/// Version of the associated-data layout.
const AAD_VERSION: u8 = 1;

/// The longest nonce of any suite.
const MAX_NONCE_LEN: usize = 24;

const TOO_LONG: EncryptionError = EncryptionError::InvalidInput("the block is too long to seal");
const INTERNAL: EncryptionError =
	EncryptionError::InvalidInput("the cipher could not be set up for this suite");

/// What a sealed block holds. Part of its authenticated data, so a block cannot be read as
/// another kind. Each kind belongs to exactly one kind of file.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
#[non_exhaustive]
#[repr(u8)]
pub enum BlockKind {
	/// A data block of an SSTable.
	SstData = 1,
	/// A partition of an SSTable's index.
	SstIndexPartition = 2,
	/// The top-level index of an SSTable.
	SstTopLevelIndex = 3,
	/// A partition of an SSTable's filter.
	SstFilterPartition = 4,
	/// The index of an SSTable's filter partitions.
	SstFilterIndex = 5,
	/// The meta-index block of an SSTable.
	SstMetaIndex = 6,
	/// One entry of a value-log file.
	VlogEntry = 7,
	/// One logical record of a WAL segment, a whole batch.
	WalBatch = 8,
	/// The body of the manifest.
	ManifestBody = 9,
}

impl BlockKind {
	/// The id the kind is bound under.
	pub const fn id(self) -> u8 {
		self as u8
	}

	/// The kind of file this kind of block lives in.
	pub const fn file_kind(self) -> FileKind {
		match self {
			Self::SstData
			| Self::SstIndexPartition
			| Self::SstTopLevelIndex
			| Self::SstFilterPartition
			| Self::SstFilterIndex
			| Self::SstMetaIndex => FileKind::Sst,
			Self::VlogEntry => FileKind::Vlog,
			Self::WalBatch => FileKind::Wal,
			Self::ManifestBody => FileKind::Manifest,
		}
	}
}

/// What a block is bound to besides its file: what it is, where it is, and how its bytes were
/// compressed before sealing.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct BlockContext {
	block_kind: BlockKind,
	position: u64,
	compression: u8,
}

impl BlockContext {
	/// The context of a block of `block_kind` at `position`, whose plaintext was compressed with
	/// the algorithm stored as `compression` (0 if the file has no such byte).
	///
	/// `position` is also the block's nonce slot, see the module documentation for what it is in
	/// each kind of file.
	pub const fn new(block_kind: BlockKind, position: u64, compression: u8) -> Self {
		Self {
			block_kind,
			position,
			compression,
		}
	}

	/// What the block holds.
	pub const fn block_kind(&self) -> BlockKind {
		self.block_kind
	}

	/// The block's position and nonce slot.
	pub const fn position(&self) -> u64 {
		self.position
	}

	/// The stored compression byte.
	pub const fn compression(&self) -> u8 {
		self.compression
	}

	/// The associated data of a block of the file `identity`, see the module documentation for
	/// the layout.
	pub fn aad(&self, identity: &FileIdentity) -> [u8; AAD_LEN] {
		let mut aad = [0u8; AAD_LEN];
		aad[0] = AAD_VERSION;
		aad[1] = identity.suite.id();
		aad[2] = identity.file_kind.id();
		aad[3] = self.block_kind.id();
		aad[4..8].copy_from_slice(&identity.key_id.to_be_bytes());
		aad[8..16].copy_from_slice(&identity.file_id.to_be_bytes());
		aad[16..32].copy_from_slice(identity.db_id.as_bytes());
		aad[32..40].copy_from_slice(&self.position.to_be_bytes());
		aad[40] = self.compression;
		aad
	}
}

/// The nonce of the block at `position` and how many of its bytes the suite uses.
///
/// The position goes into the last eight bytes, big-endian, and everything before is zero.
fn nonce_for(suite: CipherSuite, position: u64) -> ([u8; MAX_NONCE_LEN], usize) {
	let len = suite.nonce_len();
	let mut nonce = [0u8; MAX_NONCE_LEN];
	// Every suite's nonce is at least 12 bytes, so this cannot underflow.
	nonce[len - 8..len].copy_from_slice(&position.to_be_bytes());
	(nonce, len)
}

/// The AEAD of a suite with its key schedule built once.
enum Primitive {
	Aes(Box<Aes256Gcm>),
	XChaCha(Box<XChaCha20Poly1305>),
}

impl Primitive {
	fn new(suite: CipherSuite, key: &[u8; FILE_KEY_LEN]) -> Result<Self, EncryptionError> {
		let primitive = match suite {
			CipherSuite::Aes256Gcm => {
				Aes256Gcm::new_from_slice(key).map(|cipher| Self::Aes(Box::new(cipher)))
			}
			CipherSuite::XChaCha20Poly1305 => {
				XChaCha20Poly1305::new_from_slice(key).map(|cipher| Self::XChaCha(Box::new(cipher)))
			}
		};
		primitive.map_err(|_| INTERNAL)
	}

	/// Encrypts `data` in place and returns the tag. Fails only if `data` or `aad` is longer than
	/// the suite allows, and then leaves `data` as it was.
	fn seal(
		&self,
		nonce: &[u8],
		aad: &[u8],
		data: &mut [u8],
	) -> Result<[u8; TAG_LEN], EncryptionError> {
		let tag = match self {
			Self::Aes(cipher) => {
				let nonce = Nonce::<Aes256Gcm>::try_from(nonce).map_err(|_| INTERNAL)?;
				let tag = cipher
					.encrypt_inout_detached(&nonce, aad, data.into())
					.map_err(|_| TOO_LONG)?;
				<[u8; TAG_LEN]>::try_from(tag.as_slice())
			}
			Self::XChaCha(cipher) => {
				let nonce = Nonce::<XChaCha20Poly1305>::try_from(nonce).map_err(|_| INTERNAL)?;
				let tag = cipher
					.encrypt_inout_detached(&nonce, aad, data.into())
					.map_err(|_| TOO_LONG)?;
				<[u8; TAG_LEN]>::try_from(tag.as_slice())
			}
		};
		tag.map_err(|_| INTERNAL)
	}

	/// Verifies `tag` over `data` and `aad`, then decrypts `data` in place. Both suites check the
	/// tag before touching the bytes, so a failure leaves `data` as it was and nothing
	/// unauthenticated is ever exposed as plaintext.
	fn open(
		&self,
		nonce: &[u8],
		aad: &[u8],
		data: &mut [u8],
		tag: &[u8; TAG_LEN],
	) -> Result<(), EncryptionError> {
		match self {
			Self::Aes(cipher) => {
				let nonce = Nonce::<Aes256Gcm>::try_from(nonce).map_err(|_| INTERNAL)?;
				let tag = Tag::<Aes256Gcm>::try_from(tag.as_slice()).map_err(|_| INTERNAL)?;
				cipher
					.decrypt_inout_detached(&nonce, aad, data.into(), &tag)
					.map_err(|_| EncryptionError::AuthenticationFailed)
			}
			Self::XChaCha(cipher) => {
				let nonce = Nonce::<XChaCha20Poly1305>::try_from(nonce).map_err(|_| INTERNAL)?;
				let tag =
					Tag::<XChaCha20Poly1305>::try_from(tag.as_slice()).map_err(|_| INTERNAL)?;
				cipher
					.decrypt_inout_detached(&nonce, aad, data.into(), &tag)
					.map_err(|_| EncryptionError::AuthenticationFailed)
			}
		}
	}
}

/// The tag of a file header: an AEAD seal of no plaintext with `header` as the associated data,
/// under the key made for the header and the all-zero nonce of position 0.
///
/// The key is a different one from the file's data key and is used for this one message, so the
/// nonce can never repeat under it and never collides with a data block's.
pub(super) fn seal_header_tag(
	suite: CipherSuite,
	key: &[u8; FILE_KEY_LEN],
	header: &[u8],
) -> Result<[u8; TAG_LEN], EncryptionError> {
	let primitive = Primitive::new(suite, key)?;
	let (nonce, len) = nonce_for(suite, 0);
	primitive.seal(&nonce[..len], header, &mut [])
}

/// Checks a header tag made by [`seal_header_tag`]. A mismatch is `AuthenticationFailed`.
pub(super) fn open_header_tag(
	suite: CipherSuite,
	key: &[u8; FILE_KEY_LEN],
	header: &[u8],
	tag: &[u8; TAG_LEN],
) -> Result<(), EncryptionError> {
	let primitive = Primitive::new(suite, key)?;
	let (nonce, len) = nonce_for(suite, 0);
	primitive.open(&nonce[..len], header, &mut [], tag)
}

/// Seals and opens the blocks of one file. Built from a [`FileKey`], which it consumes.
///
/// The key schedule is built once, so it is cheap to keep for the life of a file and to share:
/// opening only reads it, and `FileCipher` is `Send + Sync`. Sealing is meant for the single
/// writer of the file; its position check is atomic, so even concurrent callers cannot seal the
/// same position twice, but only in-order callers will not be refused.
pub struct FileCipher {
	primitive: Primitive,
	identity: FileIdentity,
	can_seal: bool,
	/// The smallest position that may still be sealed. Starts at 0, so the first seal can use
	/// any position including 0, and moves to one past each position as it is sealed.
	next_position: AtomicU64,
}

impl fmt::Debug for FileCipher {
	fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
		f.debug_struct("FileCipher")
			.field("identity", &self.identity)
			.field("can_seal", &self.can_seal)
			.field("next_position", &self.next_position.load(Ordering::Relaxed))
			.finish_non_exhaustive()
	}
}

impl FileCipher {
	/// Builds the cipher of a file from its key, which is consumed and wiped.
	pub fn new(key: FileKey) -> Result<Self, EncryptionError> {
		let (identity, dek, can_seal) = key.into_parts();
		let primitive = Primitive::new(identity.suite, &dek)?;
		Ok(Self {
			primitive,
			identity,
			can_seal,
			next_position: AtomicU64::new(0),
		})
	}

	/// The identity of the file the cipher belongs to.
	pub const fn identity(&self) -> &FileIdentity {
		&self.identity
	}

	/// The suite the file is sealed with.
	pub const fn suite(&self) -> CipherSuite {
		self.identity.suite
	}

	/// Whether the cipher may seal. Only a cipher made from a freshly generated key may.
	pub const fn can_seal(&self) -> bool {
		self.can_seal
	}

	/// The smallest position that may still be sealed.
	pub fn next_position(&self) -> u64 {
		self.next_position.load(Ordering::Acquire)
	}

	/// Seals `data` in place and returns the tag, which the caller stores after the sealed
	/// bytes.
	///
	/// Fails with `PositionReuse` if `context.position()` is not strictly after the last
	/// position sealed with this cipher, and with `InvalidInput` for a cipher that can only
	/// open, a block kind that does not belong to the file, or position `u64::MAX`. A refused
	/// seal leaves `data` as it was.
	pub fn seal_detached(
		&self,
		context: &BlockContext,
		data: &mut [u8],
	) -> Result<[u8; TAG_LEN], EncryptionError> {
		if !self.can_seal {
			return Err(EncryptionError::InvalidInput(
				"a cipher made for an existing file cannot seal",
			));
		}
		self.check_kind(context)?;
		self.claim(context.position)?;
		let (nonce, len) = nonce_for(self.identity.suite, context.position);
		self.primitive.seal(&nonce[..len], &context.aad(&self.identity), data)
	}

	/// Seals `data` in place and appends the tag, giving `ciphertext || tag`.
	pub fn seal_append(
		&self,
		context: &BlockContext,
		data: &mut Vec<u8>,
	) -> Result<(), EncryptionError> {
		let tag = self.seal_detached(context, data.as_mut_slice())?;
		data.extend_from_slice(&tag);
		Ok(())
	}

	/// Verifies `tag` over `data` and decrypts `data` in place.
	///
	/// Fails with `AuthenticationFailed` if anything the block is bound to differs from what it
	/// was sealed with, or the bytes or the tag were changed, and then leaves `data` as it was.
	/// Nothing is decrypted, decompressed or parsed before this succeeds.
	pub fn open_detached(
		&self,
		context: &BlockContext,
		data: &mut [u8],
		tag: &[u8; TAG_LEN],
	) -> Result<(), EncryptionError> {
		self.check_kind(context)?;
		let (nonce, len) = nonce_for(self.identity.suite, context.position);
		self.primitive.open(&nonce[..len], &context.aad(&self.identity), data, tag)
	}

	/// Opens `ciphertext || tag` in place and returns the plaintext, which is the front of
	/// `sealed`. Input too short to hold a tag fails with `AuthenticationFailed`.
	pub fn open_suffix<'a>(
		&self,
		context: &BlockContext,
		sealed: &'a mut [u8],
	) -> Result<&'a mut [u8], EncryptionError> {
		let split =
			sealed.len().checked_sub(TAG_LEN).ok_or(EncryptionError::AuthenticationFailed)?;
		let (data, tag) = sealed.split_at_mut(split);
		let tag =
			<[u8; TAG_LEN]>::try_from(&*tag).map_err(|_| EncryptionError::AuthenticationFailed)?;
		self.open_detached(context, data, &tag)?;
		Ok(data)
	}

	fn check_kind(&self, context: &BlockContext) -> Result<(), EncryptionError> {
		if context.block_kind.file_kind() == self.identity.file_kind {
			Ok(())
		} else {
			Err(EncryptionError::InvalidInput(
				"the block kind does not belong to this kind of file",
			))
		}
	}

	/// Takes `position` for a seal, or refuses if it is not strictly after every position taken
	/// before. A compare-and-swap loop, so of several threads taking the same position exactly
	/// one gets it.
	fn claim(&self, position: u64) -> Result<(), EncryptionError> {
		let after = position
			.checked_add(1)
			.ok_or(EncryptionError::InvalidInput("the position is out of range"))?;
		let mut next = self.next_position.load(Ordering::Acquire);
		loop {
			if position < next {
				return Err(EncryptionError::PositionReuse);
			}
			match self.next_position.compare_exchange_weak(
				next,
				after,
				Ordering::AcqRel,
				Ordering::Acquire,
			) {
				Ok(_) => return Ok(()),
				Err(observed) => next = observed,
			}
		}
	}
}

            
           
                               

                        

              
                                
                                                            
                                  
                                                 
                                    

                                                                                           

                                                       
                                               

                     
                                                           
  

                                                                       
                                                                        
  

                                                                        
                                                              
              
                                                                                   
              
                                                                                    
                  
  

                                             
                                                    
  

                                                                                      
                                   
                                                 
     
  

        
                                                     
                                   
                                  
                 
               
                         
           
    
                                                                                        

                                                  
                                                        
                                                                                
                                                                  
                                                                                
                      
                                      
                                      
                                                        
  

        
                                                         
                                       
                                                                 
                      
                                                                 

                                                                         
                      
                               
                                                            
                                     

                                                                                          
                      
                                                                           
                                                                         
                                     
                                        
  

        
                                                      
                  
                                          
                                                    
                                                   
                                                     
                                                 
                                               
                                             
                                           
                                                    
    
                                         
                             
                                           
   
  

        
                                                
                       
                                                               
                                                                                     
                                                                           
                                                                     
                              

                                      
                                                           
                                            
                                                                                    
                 
                
                    
                    
                                             
       
     
                                                                    
                                                              

                                                      
                                     
                                      
                                                                 
                                                             
                                
    
   
  

        
                                                                                              
                                                     
                                                                       
                                                                                   
                                                 
                                                 
                                                     
                   
                   
  

        
                                                                
                       
                                             
                                     
                                
                                                         
                                                     

                                   
                                    
                                                                              

                                                                                    
                                  
                                                                  
                                                                                
                                                                                
     

                               
                                                         
                                                                                    
                   
                 
            
                                                              
     
                   
                       
            
                                                    
     

                                                    
                                                                            
                   
     
               
                   
                                
            
       
      
     
              
                   
                              
            
       
      
     
             
                   
                      
            
       
      
     
                 
                   
                                
            
       
      
     
             
                   
                                                 
                                     
              
                             
        
            
       
      
     
                                    
                
                                                                                     
                                                                                    
                                                                    
                                                          
                                                     
            
            
      
                                             
    
                             
                      
               
                                                                                       
                                              
                             
                      
               
                                                                                       
                                                  
   
  

                                                                                               
                                                                                           
                                                                      
                                                                   
              
                                                                             
            
                  
                                    
   
  

        
                                                                       
                       
                                             
                                
                                                  
                                                                            

                                                                                        
                                    
              
                                                                               
             
     

                                             
                       
                   
     
               
                   
                                        
            
       
             
      
     
              
                   
                                      
            
       
             
      
     
             
                   
                                        
            
       
             
      
     
                 
                   
                                
            
       
                                                      
      
     
                                             
                                  
             
                                                                                    
                                                                                
                                                                                
    
   
  

        
                                                               
                       
                                                               
                                                              
                                                                                     
                                
                     
                                   
                            
                               
                                                                    
                
          
                                            
                              
       
                                                                          
     
    
   
  

        
                                                                            
                       
                                                          
                          
                                    
                                                                        
                                                           
    
                                                                                   
                    
                                       
              
                                                              
                                         
     
   
  

        
                                               
                       
                                                                    
                                                                  
                                                   
                                     
                                                                          
   
  

        
                                        
                       
                                                          
                                                                           
                                                                                   

                                         
                    
                                         
                                                                    
                                                                    
                                                                           
                    
                                                                    
                                                                    
                    
                                         
   
  

        
                                                             
                                                                          
                                                                          
                                                              

                                    
                                                               
                                                  
                              
                                        
  

        
                                      
                       
                                                                    
                                                                  
                                                                
                                                                                    
                                                                       
                                                                               
                                                   
   
  

        
                                                              
                                                                          
                                                                          
                                                                               
                                                                      
                                        
                                                                     
                                               
  

        
                                                                              
                       
                                                               
                                                           
                                   
                                                              
                                                                       
                             
                                         

                                  
                                                                
                                                                       
   
  

        
                                                           
                       
                                                               
                              
                               

                              
                                   
                                                                  
                                                                       
                             
                                         

                                                       
                                                                           
   
  

                                                           
                     

                                   
                                  
    
   

                                                 
                   
   

                                                                                              
                                           
   
  

        
                                                                            
                       
                         
                                                                 
                               
                                    
                  
                                                                                        
                                                                                 
                                                         
                                               
                                                      
                                                                                       

                                                                                   
                
                                                                                  
                                  
                                                                            
                                                                   
                                  
                
                                                           
                                           
       
     
    
   
  

        
                                                                 
                       
                                                          
                                                                                
                                                        
                                              
               
                                                                                 
                                                    
                                     

                                                                
                                                                                
              
                                                       
                                    
     
   
  

                                  
                                                                             
                                                              
        
             
                                                                                   
             
  

                                 
                                                    
  

                                                                                         
                                
                       
                     
             
               
             
                   
                                
                                                                          
                                    
                                                           
                                
                                                         
                                
             
  

                                                                                         
                                                                                            
                                                                                         
                
        
                                                   
                                                                                      
                                                
                                                      
                                                            
                         
                                                                              
                                                                   
                                                            
  

                                                                                           
                                                  
        
                                                                  
                                            
                                              
                                              
                                                                                             
                                               
                         
                                                                                     
             
                    
                                                                                     
                                                                                    
                                                                        
    
                                                            
  

                                                                                           
                                                                                            
                                                                                            
                                                                                         
        
                                                          
                                                                  
                                                                     
                                                  
                              
                          
                 
     
                         
           
    
                              
                                  
                 
               
                         
           
    
                               
                                 
        
    

                                                                          
                 
    
        
                                                     
                   
                                                                       
                                                                      
                                       
                               
                                                                       
                                       
     
    
        
                                                 
                   
                                                                       
                                                                      
                                       
                                                       
                                                                       
                                       
     
    
             
                                                     
        
                                                                       
                                                                      
                                       
                               
       
                                       
     
    
                                                                              
                                  
   
                                                                   
                                                                     
                                                                                
                                                                    
                                                              

                                              
                                       
                                                      
                                                                                      

                                                                                      
               
                                                                                     
                                                                                           
   
  

        
                                                      
                                          
                                   
                                
                                     
  

        
                                       
                       
                                                                                         
                                
                                              
                                                                
                                                        
                                                   
    
   
  
 
