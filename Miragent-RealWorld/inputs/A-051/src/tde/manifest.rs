//! The container of an encrypted manifest.
//!
//! A plaintext manifest starts with its format version, the two bytes `00 01`. An encrypted one
//! starts with a magic of its own, so a reader that does not know it fails at the first thing it
//! reads, which is the manifest, before it has looked at a log, a table or a value file:
//!
           
                            
                                 
                                                                 
                                                          
                                                              
       
//!
//! The body is the encoding of the manifest that a plaintext database writes, sealed as one AEAD
//! message at nonce slot 0 under a file key of its own. Nothing about the body is in the clear
//! and there is no checksum of it: the tag is the integrity check, and a write that a crash cuts
//! short never reaches it, since the manifest is replaced atomically.
//!
//! Every byte before the crypto header is passed to it as the bytes that its tag covers, so the
//! magic, the version and the length are authenticated along with the header. The file has no
//! other length: it is exactly the 108 bytes of the prefix and the length that the prefix says,
//! which is checked before the key is touched, so a file that was cut short or that has
//! something after its tag is reported as that and not as a wrong key.
//!
//! Everything up to the end of the crypto header is readable without a key. That is what
//! [`describe_manifest`] reads: whether the manifest is encrypted and, if it is, the database,
//! the cipher suite and the key id it was written with.
//!
//! # A key for each write
//!
//! The nonce is the same for every manifest, slot 0, so what keeps a (key, nonce) pair from
//! repeating is the key: [`seal_manifest`] draws a new salt, and with it a new file key, on
//! every call, and nothing keeps the cipher or the salt of one write for the next. A write that
//! failed and is tried again is a new call, so it is a new salt.

use std::fs::File;
use std::io::Read;
use std::path::Path;
use std::sync::Arc;

use super::cipher::{BlockContext, BlockKind, FileCipher, TAG_LEN};
use super::context::EncryptionContext;
use super::header::{CryptoHeader, HEADER_LEN};
use super::identity::{DbId, FileKind};
use super::suite::CipherSuite;
use crate::error::{EncryptionError, Error, Result};

/// The first bytes of an encrypted manifest.
pub const MANIFEST_MAGIC: [u8; 7] = *b"SKVMENC";

/// The only version of this container that this build reads and writes.
pub const MANIFEST_CONTAINER_VERSION: u8 = 1;

/// Length of what comes before the crypto header: the magic, the version and the length of the
/// sealed body.
const FIXED_LEN: usize = MANIFEST_MAGIC.len() + 1 + 8;

/// Length of everything that is readable without a key, where the sealed body starts.
pub const MANIFEST_PREFIX_LEN: usize = FIXED_LEN + HEADER_LEN;

/// The file id of the manifest. There is one, and a header that names another is not its own.
const MANIFEST_FILE_ID: u64 = 0;

/// What a manifest says about itself without a key.
///
/// Every field but `encrypted` is `None` for a manifest that is not encrypted.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
#[non_exhaustive]
pub struct ManifestDescription {
	/// Whether the manifest is encrypted. A manifest that is not is not examined any further:
	/// whether it is a manifest at all is for its loader to say.
	pub encrypted: bool,
	/// The database that the manifest belongs to.
	pub db_id: Option<DbId>,
	/// The cipher suite of the database, which new files are written with.
	pub suite: Option<CipherSuite>,
	/// The key id the manifest was sealed under, which is the key that was active when it was
	/// last written. Files that were written earlier may name other key ids.
	pub key_id: Option<u32>,
}

impl ManifestDescription {
	const fn plain() -> Self {
		Self {
			encrypted: false,
			db_id: None,
			suite: None,
			key_id: None,
		}
	}
}

/// Whether `bytes`, the start of a manifest file, begin the way an encrypted manifest does. It
/// says nothing about whether the rest is well formed.
pub fn is_sealed_manifest(bytes: &[u8]) -> bool {
	bytes.starts_with(&MANIFEST_MAGIC)
}

/// Whether `bytes` are a part of the magic that is too short to say that the file is an
/// encrypted manifest: nothing, or the first bytes of it. The start of no plaintext manifest, so
/// a file like that was cut short.
pub fn is_cut_inside_manifest_magic(bytes: &[u8]) -> bool {
	bytes.len() < MANIFEST_MAGIC.len() && MANIFEST_MAGIC.starts_with(bytes)
}

fn cut_short() -> Error {
	Error::ManifestCorruption(
		"the encrypted manifest is cut short: it ends inside its header".to_string(),
	)
}

/// The fixed part of the prefix for a sealed body of `sealed_len` bytes.
fn fixed_prefix(sealed_len: u64) -> [u8; FIXED_LEN] {
	let mut fixed = [0u8; FIXED_LEN];
	let (magic, rest) = fixed.split_at_mut(MANIFEST_MAGIC.len());
	magic.copy_from_slice(&MANIFEST_MAGIC);
	if let Some((version, length)) = rest.split_first_mut() {
		*version = MANIFEST_CONTAINER_VERSION;
		length.copy_from_slice(&sealed_len.to_be_bytes());
	}
	fixed
}

/// What the prefix of an encrypted manifest holds, taken apart without a key.
struct Prefix<'a> {
	/// The bytes the header's tag covers.
	fixed: &'a [u8; FIXED_LEN],
	/// The length of the sealed body that the file says it has.
	sealed_len: u64,
	header: CryptoHeader,
}

/// Reads the prefix of an encrypted manifest, whose magic the caller has checked.
///
/// Fails with `UnsupportedVersion` for a container version this build does not know, decided
/// first, before the length, since a later version may lay the rest out differently; with a
/// corruption error for a file that ends inside the prefix; and with what
/// `CryptoHeader::decode` says for a header that is not well formed. A header that is not the
/// manifest's, another kind of file or another id, is `FileIdMismatch`.
fn parse_prefix(bytes: &[u8]) -> Result<Prefix<'_>> {
	let version = bytes.get(MANIFEST_MAGIC.len()).ok_or_else(cut_short)?;
	if *version != MANIFEST_CONTAINER_VERSION {
		return Err(EncryptionError::UnsupportedVersion.into());
	}
	let (fixed, rest) = bytes.split_first_chunk::<FIXED_LEN>().ok_or_else(cut_short)?;
	let header_bytes = rest.first_chunk::<HEADER_LEN>().ok_or_else(cut_short)?;
	let header = CryptoHeader::decode(header_bytes)?;
	if header.identity.file_kind != FileKind::Manifest
		|| header.identity.file_id != MANIFEST_FILE_ID
	{
		return Err(EncryptionError::FileIdMismatch.into());
	}
	let length = fixed.last_chunk::<8>().ok_or_else(cut_short)?;
	Ok(Prefix {
		fixed,
		sealed_len: u64::from_be_bytes(*length),
		header,
	})
}

/// Says what the start of a manifest file is, without a key.
///
/// `prefix` is the start of the file, at least its first [`MANIFEST_PREFIX_LEN`] bytes if it is
/// encrypted. What does not begin with the magic is described as not encrypted, with nothing
/// else said about it. An encrypted manifest is checked as far as it can be without a key: the
/// version, the header's own checksum and that the header is the manifest's. The tag is not, so
/// nothing here is authentic.
pub fn describe_manifest(prefix: &[u8]) -> Result<ManifestDescription> {
	if !is_sealed_manifest(prefix) {
		return Ok(ManifestDescription::plain());
	}
	let parsed = parse_prefix(prefix)?;
	let identity = parsed.header.identity;
	Ok(ManifestDescription {
		encrypted: true,
		db_id: Some(identity.db_id),
		suite: Some(identity.suite),
		key_id: Some(identity.key_id),
	})
}

/// Reads the start of the manifest file at `path` and describes it, see [`describe_manifest`].
/// Only the prefix is read, however long the file is.
pub fn describe_manifest_file(path: impl AsRef<Path>) -> Result<ManifestDescription> {
	let mut prefix = Vec::with_capacity(MANIFEST_PREFIX_LEN);
	File::open(path.as_ref())?.take(MANIFEST_PREFIX_LEN as u64).read_to_end(&mut prefix)?;
	describe_manifest(&prefix)
}

/// The position and kind of the one block of a manifest.
const BODY_BLOCK: BlockContext = BlockContext::new(BlockKind::ManifestBody, 0, 0);

/// Seals `body`, the encoding of a manifest, and returns the bytes of the encrypted manifest.
///
/// A new salt is drawn for every call, so two calls with the same body give two different
/// files, and so does the second try of a write that failed. The key is the active key of
/// `ctx`. Fails with `Error::Encryption`, in particular `KeyProvider(Unavailable)`, which may be
/// tried again, before anything is written: this only builds bytes.
pub fn seal_manifest(ctx: &EncryptionContext, body: &[u8]) -> Result<Vec<u8>> {
	let sealed_len = sealed_length(body.len())?;
	let fixed = fixed_prefix(sealed_len);
	let (header, cipher) = ctx.create_file(FileKind::Manifest, MANIFEST_FILE_ID, &fixed)?;
	assemble(&fixed, &header, &cipher, body)
}

/// The length of a body of `body_len` bytes once it is sealed.
fn sealed_length(body_len: usize) -> Result<u64> {
	body_len
		.checked_add(TAG_LEN)
		.and_then(|len| u64::try_from(len).ok())
		.ok_or_else(|| EncryptionError::InvalidInput("the manifest is too long to seal").into())
}

/// Lays out the file for a header and a cipher that were made for it, and seals `body` in it.
fn assemble(
	fixed: &[u8; FIXED_LEN],
	header: &CryptoHeader,
	cipher: &FileCipher,
	body: &[u8],
) -> Result<Vec<u8>> {
	let total = MANIFEST_PREFIX_LEN
		.checked_add(body.len())
		.and_then(|len| len.checked_add(TAG_LEN))
		.ok_or(EncryptionError::InvalidInput("the manifest is too long to seal"))?;
	let mut out = Vec::new();
	out.try_reserve_exact(total).map_err(|e| Error::Io(Arc::new(std::io::Error::from(e))))?;
	out.extend_from_slice(fixed);
	out.extend_from_slice(&header.encode());
	out.extend_from_slice(body);
	let (_, sealed) = out.split_at_mut(MANIFEST_PREFIX_LEN);
	let tag = cipher.seal_detached(&BODY_BLOCK, sealed)?;
	out.extend_from_slice(&tag);
	Ok(out)
}

/// Opens an encrypted manifest and returns the body, the encoding of the manifest.
///
/// In order: the version and the header's checksum, then the length of the file against the
/// length it says, then the key: the database (`DbIdMismatch`), the key's state, the header's
/// tag (`WrongKey`), and last the body's (`AuthenticationFailed`). A file that is cut short or
/// that has more than it says is a corruption error, and is reported whatever the key. Nothing
/// is decoded before the tag has been checked, and the only allocation is the size of the file,
/// which is already in memory.
///
/// Asks the key manager of `ctx` to make the key of the file available first, which may wait on
/// a key provider: this is for opening a database or a checkpoint, never for a write.
pub fn open_manifest(ctx: &EncryptionContext, file: &[u8]) -> Result<Vec<u8>> {
	if !is_sealed_manifest(file) {
		return Err(EncryptionError::NotEncrypted.into());
	}
	let parsed = parse_prefix(file)?;
	let sealed = file.get(MANIFEST_PREFIX_LEN..).ok_or_else(cut_short)?;
	if u64::try_from(sealed.len()).ok() != Some(parsed.sealed_len) {
		let which = if u64::try_from(sealed.len()).is_ok_and(|have| have < parsed.sealed_len) {
			"the encrypted manifest is cut short"
		} else {
			"the encrypted manifest has bytes after the end that its header gives it"
		};
		return Err(Error::ManifestCorruption(format!(
			"{which}: its header says {} bytes of sealed body and the file holds {}",
			parsed.sealed_len,
			sealed.len()
		)));
	}

	ctx.prepare(&[parsed.header.identity.key_id])?;
	let cipher =
		ctx.open_file(&parsed.header, FileKind::Manifest, MANIFEST_FILE_ID, parsed.fixed)?;

	let mut body = Vec::new();
	body.try_reserve_exact(sealed.len())
		.map_err(|e| Error::Io(Arc::new(std::io::Error::from(e))))?;
	body.extend_from_slice(sealed);
	let opened = cipher.open_suffix(&BODY_BLOCK, &mut body)?.len();
	body.truncate(opened);
	Ok(body)
}

            
           
              
                                        
                              
                                    
                                  
                                    

                                                                                           

                     
                                                           
  

                                                      
                         
                                                           
           
         
   
  

                                 
                                                    
  

                                                                      
                                                                                          

                                                                                                
                                                                                     
                                                                                                
                                                                                                 
                                                                                             
                                     
                                                                                         
                                                                   
                                                                   
                                                                   
                                                                   
                                                      
                                                                                             
                                                                   
                                                                   
                                                                   
                                                                   
                                                      

                                                  
                                                                  
                                                                     
                                                                                            
                                                                   
                                                                      
                                                             
                                             
                                                       
  

        
                                                            
                          
                                                                                     
   
                                    
                                                         
                                                                           
   
  

        
                                                          
                                                                  
                       
            
                                                                                    
                                                                                          
   
  

        
                                                                                     
                                                                                        
                                              
                                          
                                                                            
                                            
                                            
                                       
  

        
                                                          
                       
                            
                                            
                                                                      
                                                     
                                                                  
                                         
                                                                               
    
   
  

        
                                           
                                                    
                                                              
                                                   
                                                                       
                                                                 
  

        
                                              
                       
                            
                                                      
                                                       
                                          
                                                                                     
                                                                             
                                                                                     
                                                                                        
                                 
                                                                                           
   
  

                                                                          
                                                           
                
                                                  
                   
   
  

                                                           
             
                                     
                                                                          
   
  

                                                                                               
                                                       
                                                          
                                       
                                                       
                                                                         
       
  

                                                 
                                   
                      
         
  

                                                                                      
                                                                                
                                                                  
                                                                                            
                                   
                                                             
              
  

        
                                                                             
                           
                                   
                       
                                                    
                                     
                                              
                                      
                                                              

                   
                                                       
                                                                     
              
     
                    
                                                                           
              
     
                       
                                                       
                                                                                 
              
     

                                                                                     
                                                                           
                               
                               
                          
            
                       
      
                                                                          

                                                                                    
                                                                                        
                                
              
     
                                
                                
                                 
                                                                               
                                                                            
                                   
                                                  
                              
                                                 
                               
                         
                                
                                          
                                  
                                                                                
                    
                      
      
                                                                                     
                                                                                  
    
   
  

        
                                                                                 
                       
                                                    
                                               
                                              
                                                                        
                                                                                        
    
   
  

        
                                                                                                     
    
                       
                                                    
                                                                                    
                                                                                          
                       
                                                       
                                                                               
                                                             
                                                                              
                                                                                  

                                 
                                  
                  
                                                                              
                                                            
                                                                             
                                                                                 
   
  

        
                                                                                
                       
                                                    
                                           
                                                            
            
          
     
                              
                                                
                            
                                   
                                                                        
                                                          
                                                                   
                                                        
                                                                                 
              
     
                                            
                                                               
             
                                                                                          
                       
       
     
                                                                                   
                                  
                       
                                                    
                                             
      
                  
                                                   
              
                                                                                           
                        
        
      
     
    
   
  

        
                                                                             
                       
                                                        
                 
                                                                     
           
                                                                                            
                        
     
   
  

        
                                                                               
                       
                                                  
                                                                   

                                                       
                                           
                                                            
            
          
     
                                                                         
                                                                               

                                          
                                         
                                            
                                 
          
     
                                                                           
                                                                                       

                                                                       
                                          
                                                
                                    
                             
                                                                      
                                                                       
                                                                                    
   
  

        
                                                              
                                            
                                                        
                                                                         
                                                                      
  

        
                                                     
                       
                            
                                                                                   
                                             
                                             
                                       
                                                                               
                                                                                    
                                               
   
  

        
                                                                                
                       
                                                          
                                                
                                    
                                                                  
                                                       

                                                       
                                
                                              
                                            
                                         
                                
                                                                                     
   
  

        
                                                                              
                                                         
                                                     
                                
                                                                                       
                                                      
                                                            
                                                                      
  

        
                                                                                  
                                             
                                      
                                                                          
                                                                 
   
                                                          
                                                        
                                                  
  

                                                                                     
        
                                    
                                                       
                                         
                                            
                                 
                                           
                                                                     
                                                         
                               
                                             

                                                 
                                                             
                                                                       
  
 
