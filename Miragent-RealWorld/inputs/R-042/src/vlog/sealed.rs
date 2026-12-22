//! The layout of a sealed (encrypted) value-log file: its header, and how a file that a crash
//! left half made is told from one that is merely not readable with the key at hand.
//!
//! A plaintext file starts with the 31 byte [`VLogFileHeader`] and goes straight to its entries.
//! A sealed file starts the same way and carries the encryption header after it:
//!
           
                                                                  
                                                        
                                                                 
                            
       
//!
//! The file header has no checksum of its own in a plaintext file, and the encryption header's
//! tag cannot tell damage from a wrong key: a flipped bit in `created_at` would make the tag fail,
//! and the file would be reported as sealed under another key. The CRC after the file header is
//! what keeps the two apart. It is checked before the key is touched, so damage in those bytes is
//! media corruption, and a tag that fails with the CRC intact is a key (or a forgery).
//!
//! An entry of a sealed file is a single AEAD message, with nothing about it in the clear:
//!
           
                                                                             
       
//!
//! It is sealed at the byte offset of the entry in the file, which is its nonce slot, so an entry
//! cannot be moved, and with the id of the file and the database in its associated data, so
//! neither can it leave its file. The length of the key is sealed with the entry so that a
//! pointer cannot move the boundary between the key and the value, and the length of the whole
//! entry is the length that its pointer gives, so no length is stored beside it. What an offline
//! reader still sees is where each entry ends, which is what the next entry's position says,
//! and so the size of every key and value taken together.
//!
//! The version of a sealed file is the plaintext version with the top bit set. A reader that
//! does not know sealed files finds a version it does not support and stops, instead of reading
//! ciphertext as entries, and a later change of the plaintext version moves both together.

use std::fs::{File, OpenOptions};
use std::io::{self, Write};
use std::path::{Path, PathBuf};
use std::sync::Arc;

use super::{entry_lens, VLogFileHeader, ValuePointer, VLOG_FORMAT_VERSION};
use crate::error::{EncryptionError, Error, Result};
use crate::tde::{
	BlockContext,
	BlockKind,
	CryptoHeader,
	EncryptionContext,
	FileCipher,
	FileKind,
	HEADER_LEN,
	TAG_LEN,
};
use crate::CompressionType;

/// The `version` of the file header of a sealed file.
pub(crate) const SEALED_VERSION: u16 = VLOG_FORMAT_VERSION | 0x8000;

/// Length of the file header that every value-log file starts with.
const FILE_HEADER_LEN: usize = VLogFileHeader::SIZE;

/// Length of the checksum that follows the file header of a sealed file.
const CHECKSUM_LEN: usize = 4;

/// Length of the header of a sealed file, where its first entry starts.
pub(crate) const SEALED_HEADER_LEN: usize = FILE_HEADER_LEN + CHECKSUM_LEN + HEADER_LEN;

/// The first bytes of every value-log file, plaintext or sealed.
const MAGIC: [u8; 4] = VLogFileHeader::MAGIC.to_be_bytes();

/// How many other names are tried for a file that is set aside before giving up.
const ASIDE_ATTEMPTS: u32 = 1000;

/// Length of the length of the key, which opens what an entry seals.
pub(crate) const KEY_LEN_PREFIX: usize = 4;

/// What a sealed entry adds to its key and value: the length of the key, and the tag. Both suites
/// have a tag of the same length.
pub(crate) const ENTRY_OVERHEAD: usize = KEY_LEN_PREFIX + TAG_LEN;

/// The compression byte that an entry is sealed with. Entries are stored as they are given, and
/// the byte is part of what the entry is bound to.
const ENTRY_COMPRESSION: u8 = CompressionType::None as u8;

/// The header of a new sealed file, and the cipher that seals its entries.
///
/// Every call draws a new salt, so a file that is made again after a failure, or under an id
/// that an earlier file had, never shares a key with it.
fn encode_header(
	ctx: &EncryptionContext,
	file_id: u32,
	max_file_size: u64,
	compression: u8,
) -> Result<([u8; SEALED_HEADER_LEN], FileCipher)> {
	let mut file_header = VLogFileHeader::new(file_id, max_file_size, compression);
	file_header.version = SEALED_VERSION;
	let fixed = file_header.encode();

	// The tag covers every byte of the file header, so none of its fields can change without
	// the header failing to open.
	let (crypto, cipher) = ctx.create_file(FileKind::Vlog, u64::from(file_id), &fixed)?;

	let mut out = [0u8; SEALED_HEADER_LEN];
	out[..FILE_HEADER_LEN].copy_from_slice(&fixed);
	out[FILE_HEADER_LEN..FILE_HEADER_LEN + CHECKSUM_LEN]
		.copy_from_slice(&crc32fast::hash(&fixed).to_be_bytes());
	out[FILE_HEADER_LEN + CHECKSUM_LEN..].copy_from_slice(&crypto.encode());
	Ok((out, cipher))
}

/// Creates the file of a new sealed log, with its header written and fsynced, and returns it
/// with the cipher that seals its entries.
///
/// The file is created exclusively: a file that is already there is an error and is left alone,
/// never appended to. Nothing may be sealed under a key that an older file of the same name
/// used, and nothing that was written after a header that is not durable is worth having, so
/// the header is on disk before the first entry is written. The directory is the caller's to
/// fsync.
///
/// If writing or syncing the header fails, the file that was just created is set aside under
/// another name, which keeps a later start from finding a log file without a header between
/// two that have one. It holds nothing and is never deleted.
pub(crate) fn create(
	path: &Path,
	file_id: u32,
	max_file_size: u64,
	compression: u8,
	ctx: &EncryptionContext,
) -> Result<(File, FileCipher)> {
	let (header, cipher) = encode_header(ctx, file_id, max_file_size, compression)?;
	let mut file = OpenOptions::new().append(true).create_new(true).open(path)?;
	let header_is_on_disk = file.write_all(&header).and_then(|()| file.sync_all());
	if let Err(e) = header_is_on_disk {
		match set_aside(path) {
			Ok(to) => tracing::warn!(
				"The header of VLog file {file_id} could not be made durable, so the file was set \
				 aside as {to:?}: {e}"
			),
			Err(aside) => tracing::error!(
				"The header of VLog file {file_id} could not be made durable ({e}) and the file \
				 could not be set aside: {aside}"
			),
		}
		return Err(e.into());
	}
	            
  
                                                           
                                                                                         
  
	Ok((file, cipher))
}

/// Checks the header at the start of a sealed file and opens the file for reading, which is the
/// cipher that opens its entries and cannot seal.
///
/// `head` is the start of the file, at least the whole header. In order: the file header (magic,
/// and the id in it against the name of the file), its checksum, the encryption header (its own
/// checksum, then the database, the file, the key and the tag). Everything before the last step
/// is a statement about the bytes and none of it needs a key, so damage is never reported as
/// a wrong key. Any failure of the last step is a key, a different database or file, or a forgery,
/// and is never a reason to touch the file.
///
/// `prepare` asks the key manager to make the key that the header names available before it is
/// used, which may wait on a key provider. A log does that when it is opened, and never for a
/// read, which a manager must not make wait.
pub(crate) fn open_header(
	ctx: &EncryptionContext,
	file_id: u32,
	head: &[u8],
	prepare: bool,
) -> Result<FileCipher> {
	let too_short = || Error::Corruption(format!("VLog file {file_id} ends inside its header"));
	let (fixed, rest) = head.split_first_chunk::<FILE_HEADER_LEN>().ok_or_else(too_short)?;
	let file_header = VLogFileHeader::decode(fixed)?;
	if file_header.version != SEALED_VERSION {
		return Err(Error::Corruption(format!(
			"VLog file {file_id} is not a sealed file: its version is {}",
			file_header.version
		)));
	}
	let (stored, rest) = rest.split_first_chunk::<CHECKSUM_LEN>().ok_or_else(too_short)?;
	if crc32fast::hash(fixed).to_be_bytes() != *stored {
		return Err(Error::Corruption(format!(
			"The header of VLog file {file_id} does not match its checksum"
		)));
	}
	file_header.validate(file_id)?;

	let crypto = CryptoHeader::decode(rest)?;
	if prepare {
		ctx.prepare(&[crypto.identity.key_id])?;
	}
	Ok(ctx.open_file(&crypto, FileKind::Vlog, u64::from(file_id), fixed)?)
}

/// Whether `head`, the start of a file, is the start of a sealed file's header: its magic and its
/// version. A file that is shorter than that is not recognised.
pub(crate) fn is_sealed_start(head: &[u8]) -> bool {
	head.starts_with(&MAGIC)
		&& head.get(MAGIC.len()..MAGIC.len() + 2) == Some(&SEALED_VERSION.to_be_bytes()[..])
}

/// Whether `head`, the start of a file, is the start of a plaintext file's header: its magic and
/// its version. A file that is shorter than that is not recognised.
pub(crate) fn is_plain_start(head: &[u8]) -> bool {
	head.starts_with(&MAGIC)
		&& head.get(MAGIC.len()..MAGIC.len() + 2) == Some(&VLOG_FORMAT_VERSION.to_be_bytes()[..])
}

/// Whether the whole of a file that is no longer than a sealed header is what a crash during its
/// creation leaves: nothing, zeros, a part of a header, or a whole header that is damaged. Such a
/// file holds no entry, because the header is made durable before the first entry is written.
///
/// What it must not be is a file whose header is intact and whose key does not fit, a plaintext
/// file or a file of a later format: those are never torn, however short. A header counts as
/// intact when both of its checksums hold, and a wrong key leaves them as they are.
pub(crate) fn is_torn(file: &[u8]) -> bool {
	if file.len() > SEALED_HEADER_LEN {
		return false;
	}
	if file.iter().all(|&byte| byte == 0) {
		return true;
	}
	// A part of the header is the start of what was written: the magic, then the sealed version.
	let magic = file.len().min(MAGIC.len());
	if file.get(..magic) != MAGIC.get(..magic) {
		return false;
	}
	if let Some(version) = file.get(MAGIC.len()..MAGIC.len() + 2) {
		if version != SEALED_VERSION.to_be_bytes() {
			return false;
		}
	}
	if file.len() < SEALED_HEADER_LEN {
		return true;
	}

	let Some((fixed, rest)) = file.split_first_chunk::<FILE_HEADER_LEN>() else {
		return true;
	};
	let Some((stored, crypto)) = rest.split_first_chunk::<CHECKSUM_LEN>() else {
		return true;
	};
	if crc32fast::hash(fixed).to_be_bytes() != *stored {
		return true;
	}
	// A header that decodes, or that a later format wrote on purpose, is not damaged.
	matches!(CryptoHeader::decode(crypto), Err(EncryptionError::MalformedHeader))
}

/// What an entry seals before it is sealed: the length of the key, the key and the value, in a
/// buffer that has room for the tag as well, so that sealing does not move it.
///
/// A refused allocation is an error here, before any position is taken, and leaves the writer as
/// it was.
pub(crate) fn frame(key: &[u8], value: &[u8]) -> Result<Vec<u8>> {
	let (key_len, _) = entry_lens(key.len(), value.len())?;
	let size = key
		.len()
		.checked_add(value.len())
		.and_then(|content| content.checked_add(ENTRY_OVERHEAD))
		.ok_or_else(|| Error::InvalidArgument("a VLog entry is too large".to_string()))?;
	let mut entry = Vec::new();
	entry.try_reserve_exact(size).map_err(|e| Error::Io(Arc::new(io::Error::from(e))))?;
	entry.extend_from_slice(&key_len.to_be_bytes());
	entry.extend_from_slice(key);
	entry.extend_from_slice(value);
	Ok(entry)
}

/// Seals an entry that [`frame`] made, in place, for the position `offset` of its file: the
/// ciphertext followed by the tag is what is stored.
///
/// The cipher takes the position for good the moment it is asked, and refuses a position that is
/// not after the last one it took, so a caller that tries again after a failure is told no,
/// instead of sealing different bytes under a nonce that was used.
pub(crate) fn seal(cipher: &FileCipher, offset: u64, entry: &mut Vec<u8>) -> Result<()> {
	let at = BlockContext::new(BlockKind::VlogEntry, offset, ENTRY_COMPRESSION);
	Ok(cipher.seal_append(&at, entry)?)
}

/// Opens an entry that was read from the file for `pointer`, and returns its value.
///
/// Nothing in `stored` is looked at before it has authenticated, except to compute its CRC-32,
/// which is checked first because it is cheap: a mismatch means the bytes are not what was
/// written, a pointer to something else, or damage, and is told apart from a failure of the tag,
/// where the bytes are what the pointer says and the key or the file is not.
///
/// The pointer is not trusted either: its sizes must give the length of what was read, and the
/// length of the key, which was sealed with the entry, must be the one the pointer gives.
pub(crate) fn open_entry(
	cipher: &FileCipher,
	pointer: &ValuePointer,
	mut stored: Vec<u8>,
) -> Result<Vec<u8>> {
	let place = || format!("file_id={}, offset={}", pointer.file_id, pointer.offset);
	if u64::try_from(stored.len()).ok() != Some(pointer.total_entry_size()) {
		return Err(Error::Corruption(format!(
			"A sealed VLog entry ({}) is {} bytes and its pointer gives other sizes",
			place(),
			stored.len()
		)));
	}
	if crc32fast::hash(&stored) != pointer.checksum {
		return Err(Error::Corruption(format!(
			"CRC32 mismatch of a sealed VLog entry ({})",
			place()
		)));
	}

	let at = BlockContext::new(BlockKind::VlogEntry, pointer.offset, ENTRY_COMPRESSION);
	let sealed_len = cipher.open_suffix(&at, &mut stored)?.len();
	stored.truncate(sealed_len);

	let key_len = stored.first_chunk::<KEY_LEN_PREFIX>().map(|prefix| u32::from_be_bytes(*prefix));
	let value_start = match key_len {
		Some(key_len) if key_len == pointer.key_size => KEY_LEN_PREFIX + key_len as usize,
		_ => {
			return Err(Error::Corruption(format!(
				"The pointer to a sealed VLog entry ({}) gives another length of the key than \
				 the entry",
				place()
			)))
		}
	};
	if value_start > stored.len() {
		return Err(Error::Corruption(format!(
			"A sealed VLog entry ({}) is too short for its key",
			place()
		)));
	}
	stored.drain(..value_start);
	Ok(stored)
}

/// Renames a file that must not be used, and must not be lost, to a name that the log does not
/// read: `<name>.torn`, or `<name>.torn.1` and so on if that is taken. Returns the new path.
pub(crate) fn set_aside(path: &Path) -> io::Result<PathBuf> {
	let mut base = path.as_os_str().to_owned();
	base.push(".torn");
	let mut target = PathBuf::from(&base);
	for attempt in 1..=ASIDE_ATTEMPTS {
		if !target.exists() {
			std::fs::rename(path, &target)?;
			return Ok(target);
		}
		let mut name = base.clone();
		name.push(format!(".{attempt}"));
		target = PathBuf::from(name);
	}
	Err(io::Error::other("no free name to set a file aside under"))
}

#[cfg(all(test, not(target_arch = "wasm32")))]
mod tests {
	use std::sync::Arc;

	use tempfile::TempDir;

	use super::*;
	use crate::tde::{CipherSuite, DbId, FileIdentity, FileKey, SoftwareKeyManager};

	const SUITES: [CipherSuite; 2] = [CipherSuite::Aes256Gcm, CipherSuite::XChaCha20Poly1305];
	const FILE_ID: u32 = 0x0102_0304;
	const MAX_FILE_SIZE: u64 = 0x0A0B_0C0D_0E0F_1011;

	fn db_id() -> DbId {
		DbId::from_bytes([0xD0; 16])
	}

	fn context_with_root(suite: CipherSuite, root: u8) -> EncryptionContext {
		EncryptionContext::new(Arc::new(SoftwareKeyManager::new([root; 32])), db_id(), suite)
	}

	fn context(suite: CipherSuite) -> EncryptionContext {
		context_with_root(suite, 0x11)
	}

	/// A new sealed file under `dir`, and its bytes.
	fn made(dir: &TempDir, ctx: &EncryptionContext) -> (PathBuf, Vec<u8>) {
		let path = dir.path().join("00000000000000000001.vlog");
		let (file, _cipher) = create(&path, FILE_ID, MAX_FILE_SIZE, 0, ctx).unwrap();
		drop(file);
		let bytes = std::fs::read(&path).unwrap();
		(path, bytes)
	}

	/// The same bytes with the checksum of the encryption header fixed, so that a change reaches
	/// the checks that come after the checksum.
	fn with_fixed_crypto_crc(mut bytes: Vec<u8>) -> Vec<u8> {
		let crc = crc32fast::hash(&bytes[35..123]);
		bytes[123..127].copy_from_slice(&crc.to_be_bytes());
		bytes
	}

	/// The same bytes with the checksum of the file header fixed.
	fn with_fixed_file_crc(mut bytes: Vec<u8>) -> Vec<u8> {
		let crc = crc32fast::hash(&bytes[..31]);
		bytes[31..35].copy_from_slice(&crc.to_be_bytes());
		bytes
	}

	fn open(ctx: &EncryptionContext, bytes: &[u8]) -> Result<FileCipher> {
		open_header(ctx, FILE_ID, bytes, true)
	}

	fn encryption_error<T>(result: Result<T>) -> EncryptionError {
		match result {
			Err(Error::Encryption(e)) => e,
			Err(other) => panic!("expected an encryption error, got {other:?}"),
			Ok(_) => panic!("expected an encryption error, it succeeded"),
		}
	}

	fn is_corruption<T>(result: Result<T>) -> bool {
		matches!(result, Err(Error::Corruption(_)))
	}

	       
	                                                
                       
                                     
                                                
                                               
                                              

                                                                     
                                     
                                         
                                                      
                                                                               
                                           
                                                       

                                               
                                                                          
                                       
                                                            
                                                         
                                                           
                                              
                                            
   
  

	       
	                                                                    
                       
                                     
                            
                                                           
                                                                                 
                                             

                                            
                              
                               
                                                    

                                                    
                                        
                                                
                                      
   
  

	       
	                                                                  
                                    
                                            
                                                          
                                                                

                                                                  
                                 
                                                                
                                                    
    
                                                
                                                                           
                                                                       
                                                                 
  

	       
	                                                         
                                    
                                                    
                                                           
                                                            
                                 
                                                          
   
                                                                                 
                                                                   
                                     
                                       
  

	       
	                                                  
                                    
                                            
                                                          
                                                          
                                                         
          
                                  
                                                                      
    
  

	       
	                                                                    
                       
                                     
                            
                                     
                                                                                        
                                               
                                           
                                    
                        
                                                                                       

                                                                                     
                
                
                                                                  
                                
                 
       
     
    
   
  

	       
	                                                                         
                                    
                                            
                                    
                                                                                           
                                                                        

                                                                                           
                
                          
                                                               
                                             
             
                                                                     
                                  
    
  

	       
	                                                                                    
                       
                                     
                            
                                     
                                                                      
                
                                                              
                                    
                                     
                                     
                                     
                                       
                                        
                                        
                                          
                                          
     
                                
                                    
                        
               
                                            
                                      
                                               
      
               
                                                                   
              
                
      
    
                                                                 
                                 
                                    
                        
               
                                            
                                      
                
      
    
   
  

	       
	                                                                    
                                    
                                            
                                    
                                                                                           
                          
                                                                                           
                                        
                                          
             
                                         
                                   
                                                                   
    
  

	       
	                                                               
                                    
                                            
                                    

                                                                   
                                                                                     

                                        
                                                 
                                
                          
    
                                                                                       

                                                       
                                                         
                                     
                                   
                            
                                                                            
                                                                                    
  

	       
	                                                
                                    
                                            
                                    
                                   
                                          
                                                            
   
                                                                                
                                                                                            
                                            
                                                                      
                                             
  

	       
	                                                 
                                    
                                            
                                    

                                                                                 
                        
                                
                                
                                
                                 
                                  
                                  
                                    
                          
                                                                            
                                              
                              
                                
                                                                                              
                                  
                   
                             
                          
                    
                             
  

	       
	                                                 
                                    
                                                    
                                    

                                                                                      
                                                                                
                            
                                               
                                 
                 
                             
                   
                                                                                          
                                                                                         
                                                                      
                            
                                 
                                      
                                                                                              
                                 
                            
                              
                                               
                                                                                      
                        
                                                                      
                                           
                            
  

	       
	                                                                         
                                    
                                                          
                                           
                                        
                                                                       
                          
                                                       

                                            
                                         
                                                                          
                                                                                      
                                                         

                                                    
                                       
                                                                                      
                                                               
   
  
	// The vectors below come from an independent computation (OpenSSL's AES-256-GCM and
	// ChaCha20-Poly1305, with HChaCha20 for the extended nonce, and the standard library's HMAC
	// for HKDF-SHA256 and zlib's CRC-32): the file key and the header key from the root, the salt
	// and the identity, the associated data and the nonce from the position, and the CRC-32 of
	// the stored bytes. Inputs: root bytes 00..1f, salt bytes 20..3f, database id bytes a0..af,
	// key id 1, file id 0x0A0B0C0D, created_at 0x0123456789ABCDEF, max_file_size 0x01000000.
	// Two entries per suite: the key "canary-key-1" with the 32 bytes 40..5f, at offset 127, and
	// an empty key with an empty value after it, at 191.
	const HEADER_AES: &str = "564c4f4780010a0b0c0d0123456789abcdef0000000001000000000000000022\
		f45a8e534b5444010102000000000100000000a0a1a2a3a4a5a6a7a8a9aaabac\
		adaeaf000000000a0b0c0d202122232425262728292a2b2c2d2e2f3031323334\
		35363738393a3b3c3d3e3f01ec24a91b60f89a99ad684fe7b589893376d34a";
	const ENTRY_0_AES: &str = "331116114ab8c10f4a4d6f00171aee5c3bfd819c35752cc34732b0de4eeff467\
		9a159fa5133965b611d35e2a7904d1938c39a896981f740c68848824a9e0cb4d";
	const ENTRY_0_AES_CRC: u32 = 0xb0d74020;
	const ENTRY_1_AES: &str = "78dff77a60d1cdca93e8363f6f783b44a0b7df13";
	const ENTRY_1_AES_CRC: u32 = 0x10a5bd58;
	const HEADER_XCHACHA: &str = "564c4f4780010a0b0c0d0123456789abcdef0000000001000000000000000022\
		f45a8e534b5444010202000000000100000000a0a1a2a3a4a5a6a7a8a9aaabac\
		adaeaf000000000a0b0c0d202122232425262728292a2b2c2d2e2f3031323334\
		35363738393a3b3c3d3e3f2c53c1514d14a2c170bd259fb0aa8970bd84cbf5";
	const ENTRY_0_XCHACHA: &str =
		"81d69f2c996dadf7cf07e37f0bac24f03e12f2c261bf6208496c46abbd61636b\
		2680987fd3181dec2c79d82c40c4a58dfe06a15291cc2509fd749f7ab0f23f32";
	const ENTRY_0_XCHACHA_CRC: u32 = 0x0803d573;
	const ENTRY_1_XCHACHA: &str = "0e98dc1b67ba2cbdeb53cd56849c1f45786f3673";
	const ENTRY_1_XCHACHA_CRC: u32 = 0x5049ec30;

	const KAT_FILE_ID: u32 = 0x0A0B_0C0D;

	fn kat_root() -> [u8; 32] {
		std::array::from_fn(|i| i as u8)
	}

	fn kat_salt() -> [u8; 32] {
		std::array::from_fn(|i| 0x20 + i as u8)
	}

	fn kat_db() -> DbId {
		DbId::from_bytes(std::array::from_fn(|i| 0xA0 + i as u8))
	}

	/// The cipher of the file of the vectors, which seals if `can_seal` and otherwise only opens.
	fn kat_cipher(suite: CipherSuite, can_seal: bool) -> FileCipher {
		let identity =
			FileIdentity::new(suite, FileKind::Vlog, 1, u64::from(KAT_FILE_ID), kat_db());
		FileCipher::new(FileKey::derive_for_test(&kat_root(), kat_salt(), identity, can_seal))
			.unwrap()
	}

	fn unhex(hex: &str) -> Vec<u8> {
		(0..hex.len()).step_by(2).map(|i| u8::from_str_radix(&hex[i..i + 2], 16).unwrap()).collect()
	}

	fn hex(bytes: &[u8]) -> String {
		bytes.iter().map(|byte| format!("{byte:02x}")).collect()
	}

	       
	                                                                      
                                      
                                                                              
               
    
                           
               
                                                                     
     
    
                                   
                   
                                                                                     
     
    
                                        
                                                                                
                              
                                               
                                                                    
                                           
                                                
                                                             
                                                      
                                          
                                    
                                                  
             
          
     
                                                           

                                                                            
                                        
                                         
                                             
                                                                      
                                   
                                               
                                               
                                                                                
                                             

                                       
                 
            
                      
                        
         
      
                                                                  
                                                                                 
                                    
    
   
  

	       
	                                                    
                       
                                                                              
                           
                              
                                                                   
    
                                                                    
                                                 
                                                                                       
                                                                      
                                               
                                                          

                                       
       
            
                    
                      
                             
      
                                                               
                                 
                                                                     
    
   
                                                     
                                                                          
  

	       
	                                                                            
                                               
                                                   
                                                    
                                                                                       
                                                       
                                                      
                                                        
                       
                                                                          
   

                                                                                   
                                
                                
                            
                                                              
                                   

                                                        
                                                                  
                                                                       
  

	       
	                                                                                
                       
                                                                              
                                                           
                                            
                                                                               
                                                                                      

                              
                                 
                    
                                                             
            
                                                               
                           
      
                                                                                        
               
                               
                                     
                      
      
               
                                                         
                                           
                           
      
    
   
  

	       
	                                                                            
                       
                                                                              
                                                           
                                            
                                                                              

                                                                                         
                 
                                                                
                              
            
                     
      
               
                                                                   
                                           
                                 
      
    

                                                      
                 
                                                                                  
                  
                                                                                       
               
              
                                                                      
                                         
     

                                                                                         
                                                                                      
                                                                       
                                
              
                
                     
      
                                                                      
            
                                                                  
                                                   
      
    

                                                                                          
                                                                           
                                                                                   
                               
              
                
                     
      
                                                                         
    
                                                                 
                                                                       
                                                                    
                                    
            
            
                                       
       
   
  

	       
	                                
                       
                                        
                                              
                                           

                                                                                          
                                                                                        
                                   
                                               
                               
               
                                                         
                                    
                                 
      
                              
    
                                              
                                           

                                                                                      
           
                                              
                                         
                    
                                                      
                                    
      
                                                      
                
               
                                                            
         
     
             
                    
                                                   
                                    
      
   
  
}
