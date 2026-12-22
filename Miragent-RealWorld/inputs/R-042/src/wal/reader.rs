use std::fs::File;
use std::io::{self, Read, Seek, SeekFrom};
use std::vec::Vec;

use crate::error::EncryptionError;
use crate::tde::{FileCipher, HEADER_MAGIC};
use crate::vfs::File as VfsFile;
use crate::wal::{
	calculate_crc32,
	sealed,
	validate_record_type,
	CompressionType,
	CorruptionError,
	Error,
	IOError,
	RecordType,
	Result,
	WalContext,
	BLOCK_SIZE,
	HEADER_SIZE as WAL_RECORD_HEADER_SIZE,
};

/// Reporter interface for WAL corruption and errors.
///
/// Implementations of this trait can be provided to Reader to handle
/// corruption and other errors encountered during WAL replay.
pub trait Reporter {
	/// Called when corruption is detected.
	///
	/// # Parameters
	/// - `bytes`: Approximate number of bytes dropped due to corruption
	/// - `reason`: Description of the corruption
	/// - `log_number`: The log number where corruption was found
	fn corruption(&mut self, bytes: usize, reason: &str, log_number: u64);
}

/// What a reader of a sealed segment knows once it has read and authenticated the header of the
/// segment.
struct SealedSegment {
	/// Opens the batches of the segment. It cannot seal.
	cipher: FileCipher,

	/// How the batches of the segment were compressed before they were sealed.
	compression: CompressionType,

	/// The index of the last batch that was read, 0 before the first: the position the next one is
	/// opened at is one more. The reader counts, because the index is not stored.
	index: u64,
}

/// An error that says the bytes are not what a writer wrote, as a torn write leaves them: the
/// reader reports it as corruption, which recovery may repair if nothing valid follows it.
fn physical(what: &str) -> Error {
	Error::IO(IOError::new(io::ErrorKind::Other, what))
}

/// Reader reads records from a single WAL file using block-based buffering.
///
/// Reads entire 32KB blocks into a buffer. When fewer than HEADER_SIZE bytes
/// remain, the remainder is discarded (it's padding) and the next block is
/// read.
pub(crate) struct Reader {
	/// The underlying file handle
	file: File,

	/// Buffer holding the current block's data
	buffer: Box<[u8; BLOCK_SIZE]>,

	/// End of valid buffer data.
	buffer_end: usize,

	/// Current read position within the buffer
	buffer_offset: usize,

	/// File offset at the end of the current buffer
	end_of_buffer_offset: usize,

	/// Whether EOF has been reached
	eof: bool,

	/// Whether a read error has occurred
	read_error: bool,

	/// Buffer for accumulating record fragments
	rec: Vec<u8>,

	/// Current record type being processed
	cur_rec_type: RecordType,

	/// Error encountered (if any)
	err: Option<Error>,

	/// Optional reporter for corruption/errors
	reporter: Option<Box<dyn Reporter>>,

	/// Log number for this WAL
	log_number: u64,

	/// Compression type (if SetCompressionType record was read)
	compression_type: CompressionType,

	/// Whether compression type record has been read
	compression_type_record_read: bool,

	/// Whether the segment is read as sealed, and under what.
	context: WalContext,

	/// The header of the segment, once it is read: only a sealed segment has one.
	sealed: Option<SealedSegment>,

	/// Where in the file the physical record that was last looked at begins.
	record_start: usize,

	/// The length that the header of that record gave, if its header was read.
	parsed_length: Option<usize>,
}

impl Reader {
	                                                                                  
	            
	                                       
                                                             
  

	/// Creates a reader of the segment `log_number` for a WAL whose segments are as `context`
	/// says.
	pub(crate) fn with_context(
		file: File,
		reporter: Option<Box<dyn Reporter>>,
		log_number: u64,
		context: &WalContext,
	) -> Self {
		Reader {
			context: context.clone(),
			sealed: None,
			record_start: 0,
			parsed_length: None,
			file,
			buffer: Box::new([0; BLOCK_SIZE]),
			buffer_offset: 0,
			buffer_end: 0,
			end_of_buffer_offset: 0,
			eof: false,
			read_error: false,
			rec: Vec::new(),
			cur_rec_type: RecordType::Empty,
			err: None,
			reporter,
			log_number,
			compression_type: CompressionType::None,
			compression_type_record_read: false,
		}
	}

	/// Returns the compression type detected from the WAL file.
	///
	/// This is set when a SetCompressionType record is read from the file.
	/// Returns `CompressionType::None` if no compression record was found.
	pub(crate) fn get_compression_type(&self) -> CompressionType {
		self.compression_type
	}

	/// Reports corruption to the reporter if present.
	fn report_corruption(&mut self, bytes: usize, reason: &str) {
		if let Some(ref mut reporter) = self.reporter {
			reporter.corruption(bytes, reason, self.log_number);
		}
	}

	/// Returns the number of bytes remaining in the current buffer.
	fn buffer_remaining(&self) -> usize {
		self.buffer_end - self.buffer_offset
	}

	/// Reads the next block from the file into the buffer.
	///
	/// This discards any remaining bytes in the current buffer (which would be
	/// padding at the end of a block) and reads a fresh block.
	///
	/// Returns true if more data was read, false if EOF or error.
	fn read_more(&mut self) -> Result<bool> {
		if self.eof || self.read_error {
			return Ok(false);
		}

		// Discard remaining bytes (padding) and read next full block
		self.buffer_end = 0;
		self.buffer_offset = 0;
		loop {
			match self.file.read(&mut self.buffer[self.buffer_end..]) {
				Ok(0) => {
					self.eof = true;

					if self.buffer_end == 0 {
						return Ok(false);
					}

					return Ok(true);
				}
				Ok(n) => {
					self.buffer_end += n;
					self.end_of_buffer_offset += n;

					if self.buffer_end < BLOCK_SIZE {
						continue;
					}

					return Ok(true);
				}
				Err(e) => {
					self.read_error = true;
					self.buffer_end = 0;
					return Err(Error::IO(IOError::new(e.kind(), &e.to_string())));
				}
			}
		}
	}

	/// Parses the header from the current buffer position.
	/// Assumes there are at least WAL_RECORD_HEADER_SIZE bytes available.
	fn parse_header(&mut self) -> (u32, u16, u8) {
		let header = &self.buffer[self.buffer_offset..self.buffer_offset + WAL_RECORD_HEADER_SIZE];
		let crc = u32::from_be_bytes([header[0], header[1], header[2], header[3]]);
		let length = u16::from_be_bytes([header[4], header[5]]);
		let record_type = header[6];
		self.buffer_offset += WAL_RECORD_HEADER_SIZE;
		(crc, length, record_type)
	}

	pub(crate) fn read(&mut self) -> Result<(&[u8], u64)> {
		if let Some(err) = &self.err {
			return Err(err.clone());
		}

		match self.next() {
			Ok(_) => {
				// Return the file position immediately after this record
				// (not end of buffer, which would be same for all records in a block)
				let offset = self.end_of_buffer_offset - self.buffer_remaining();
				Ok((&self.rec, offset as u64))
			}
			Err(e) => {
				// Check if the error is an UnexpectedEof
				if let Error::IO(io_err) = &e {
					if io_err.kind() == io::ErrorKind::UnexpectedEof {
						self.err = Some(e.clone());
						return Err(e);
					}
				}

				// A key, a tag that fails, or a record that was written on purpose and that a
				// writer of the segment does not write: not damage, so never
				// reported as corruption, which is what recovery repairs.
				if e.is_integrity_failure() {
					self.err = Some(e.clone());
					return Err(e);
				}

				// Damage in a sealed segment that is followed by records that pass their checksum
				// is not the end of a torn write: something was lost from the
				// middle.
				if self.context.is_sealed() {
					let followed = match self.records_follow() {
						Ok(followed) => followed,
						Err(failure) => {
							self.err = Some(failure.clone());
							return Err(failure);
						}
					};
					if followed {
						let gap = Error::IndexGap {
							segment_id: self.log_number,
							offset: self.record_start as u64,
						};
						tracing::error!("WAL index gap: {gap}");
						self.err = Some(gap.clone());
						return Err(gap);
					}
				}

				// Calculate error offset and gather debugging info
				let error_offset = self.end_of_buffer_offset - self.buffer_remaining();
				let file_size = self.file.seek(SeekFrom::End(0)).unwrap_or(0);
				let block_number = error_offset / BLOCK_SIZE;
				let offset_within_block = error_offset % BLOCK_SIZE;

				// Detailed error logging for debugging
				tracing::error!(
					"WAL corruption detected: \
					log_number={}, \
					error_offset={} (0x{:X}), \
					file_size={} bytes, \
					block_number={}, \
					offset_within_block={}, \
					buffer_offset={}, \
					buffer_len={}, \
					end_of_buffer_offset={}, \
					eof={}, \
					compression={:?}, \
					accumulated_record_len={}, \
					current_record_type={:?}, \
					error=\"{}\"",
					self.log_number,
					error_offset,
					error_offset,
					file_size,
					block_number,
					offset_within_block,
					self.buffer_offset,
					self.buffer_end,
					self.end_of_buffer_offset,
					self.eof,
					self.compression_type,
					self.rec.len(),
					self.cur_rec_type,
					e
				);

				// Fixed behavior: Tolerate tail corruption, enable repair
				let corruption_err = Error::Corruption(CorruptionError::new(
					io::ErrorKind::Other,
					e.to_string().as_str(),
					self.log_number,
					error_offset as u64,
				));

				// Report corruption and return error (caller will handle repair)
				self.report_corruption(self.rec.len(), &e.to_string());
				self.err = Some(corruption_err.clone());
				Err(corruption_err)
			}
		}
	}

	fn next(&mut self) -> Result<()> {
		if self.context.is_sealed() {
			self.next_sealed()
		} else {
			self.next_plain()
		}
	}

	fn next_plain(&mut self) -> Result<()> {
		self.rec.clear();
		let mut fragment_index = 0;

		loop {
			self.record_start = self.end_of_buffer_offset - self.buffer_remaining();

			// When < HEADER_SIZE bytes remain, discard them (padding) and read next block
			if self.buffer_remaining() < WAL_RECORD_HEADER_SIZE {
				if self.buffer_end != BLOCK_SIZE && self.buffer_remaining() > 0 {
					// We are reading a partial block, and have data remaining so we are recovering
					// from a torn write.
					return Err(Error::IO(IOError::new(
						io::ErrorKind::Other,
						"partially written record",
					)));
				}

				if !self.read_more()? {
					return Err(Error::IO(IOError::new(
						io::ErrorKind::UnexpectedEof,
						"reached end of file",
					)));
				} else {
					continue;
				}
			}

			// Parse header from buffer
			let (crc, length, type_byte) = self.parse_header();

			// A segment that starts with the header record of a sealed segment is not a plaintext
			// segment, and nothing in it is read as one: a WAL that is not configured for
			// encryption does not repair it either.
			if self.record_start == 0
				&& (type_byte == RecordType::SegmentHeader as u8 || self.payload_is_crypto_header())
			{
				return Err(EncryptionError::NotConfigured.into());
			}
			self.cur_rec_type = RecordType::from_u8(type_byte)?;

			// If the type is Empty (0), it's a padded block.
			// Discard the rest of the buffer and read next block.
			if self.cur_rec_type == RecordType::Empty {
				// Verify remaining bytes are zeros
				let remaining = self.buffer_remaining();
				if remaining > 0 {
					let zeros = &self.buffer[self.buffer_offset..self.buffer_offset + remaining];
					if !zeros.iter().all(|&c| c == 0) {
						return Err(Error::IO(IOError::new(
							io::ErrorKind::Other,
							"non-zero byte in padding area",
						)));
					}
				}
				// Discard rest of buffer and continue (read_more will be called next iteration)
				self.buffer_offset = self.buffer_end;
				continue;
			}

			// Handle SetCompressionType metadata record
			if self.cur_rec_type == RecordType::SetCompressionType {
				// Record must fit in current buffer
				if (length as usize) > self.buffer_remaining() {
					return Err(Error::IO(IOError::new(
						io::ErrorKind::Other,
						"truncated compression type record",
					)));
				}

				// Parse and store compression type
				if length > 0 {
					let compression_byte = self.buffer[self.buffer_offset];
					self.buffer_offset += length as usize;
					self.compression_type = CompressionType::from_u8(compression_byte)?;
					self.compression_type_record_read = true;
				}
				continue; // Don't return this as a data record
			}

			// Validate the record type for fragment sequencing
			validate_record_type(self.cur_rec_type, fragment_index)?;

			// Each physical record (header + data) must fit within a single block
			if (length as usize) > self.buffer_remaining() {
				return Err(Error::IO(IOError::new(
					io::ErrorKind::Other,
					"bad record length - exceeds block boundary",
				)));
			}

			// Read record data from buffer
			let record_data =
				&self.buffer[self.buffer_offset..self.buffer_offset + length as usize];

			// Validate the checksum
			let calculated_crc = calculate_crc32(&[type_byte], record_data);
			if calculated_crc != crc {
				return Err(Error::IO(IOError::new(io::ErrorKind::Other, "checksum mismatch")));
			}

			// Append record data to output buffer and advance position
			self.rec.extend_from_slice(record_data);
			self.buffer_offset += length as usize;

			if self.cur_rec_type == RecordType::Last || self.cur_rec_type == RecordType::Full {
				break;
			}

			fragment_index += 1;
		}

		// Decompress if compression is enabled
		if self.compression_type == CompressionType::Lz4 && !self.rec.is_empty() {
			self.rec = lz4_flex::decompress_size_prepended(&self.rec).map_err(|e| {
				Error::IO(IOError::new(
					io::ErrorKind::InvalidData,
					&format!("LZ4 decompression failed: {}", e),
				))
			})?;
		}

		Ok(())
	}

	/// Whether the payload that starts at the current position begins like an encryption header.
	/// The first record of a plaintext segment is never one, and a sealed segment whose type byte
	/// rotted is still told apart from damage by it.
	fn payload_is_crypto_header(&self) -> bool {
		self.buffer.get(self.buffer_offset..self.buffer_offset + HEADER_MAGIC.len()).is_some_and(
			|magic| {
				self.buffer_offset + HEADER_MAGIC.len() <= self.buffer_end && magic == HEADER_MAGIC
			},
		)
	}

	/// Makes sure that the header of a record is in the buffer. `false` means that the next block
	/// was just read, and the caller looks again.
	fn header_in_buffer(&mut self) -> Result<bool> {
		self.record_start = self.end_of_buffer_offset - self.buffer_remaining();
		if self.buffer_remaining() >= WAL_RECORD_HEADER_SIZE {
			return Ok(true);
		}
		if self.buffer_end != BLOCK_SIZE && self.buffer_remaining() > 0 {
			// A partial block with data remaining: recovering from a torn write.
			return Err(physical("partially written record"));
		}
		if !self.read_more()? {
			return Err(Error::IO(IOError::new(
				io::ErrorKind::UnexpectedEof,
				"reached end of file",
			)));
		}
		Ok(false)
	}

	/// Reads the next batch of a sealed segment: the physical records of it are put together as
	/// they are in a plaintext one, and then, before anything is decompressed or decoded, opened
	/// at the next index.
	///
	/// What is damage and what is not is decided here. A physical record that fails its checksum,
	/// that is cut short or zeroed, is damage of the kind a torn write leaves (the caller of `read`
	/// turns it into an index gap if records that pass their checksum follow it). A record that
	/// passes its checksum and is not a batch, or is out of sequence, was written on purpose by
	/// someone who is not a writer of the segment, and so is a batch that fails to authenticate:
	/// neither is damage and neither is ever repaired.
	fn next_sealed(&mut self) -> Result<()> {
		if self.sealed.is_none() {
			self.read_segment_header()?;
		}

		self.rec.clear();
		let mut fragment_index = 0;

		loop {
			self.parsed_length = None;
			if !self.header_in_buffer()? {
				continue;
			}
			let at = self.record_start as u64;
			let (crc, length, type_byte) = self.parse_header();
			let length = usize::from(length);
			self.parsed_length = Some(length);

			if type_byte == RecordType::Empty as u8 {
				// A writer never frames a record of this type, so this is a zeroed part of the
				// file: padding at the end of the segment, or a block that was lost.
				if crc != 0 || length != 0 {
					return Err(physical("a record of type zero that is not zero"));
				}
				let rest = self.buffer.get(self.buffer_offset..self.buffer_end).unwrap_or(&[]);
				if rest.iter().any(|&byte| byte != 0) {
					return Err(physical("non-zero byte in padding area"));
				}
				if self.valid_record_in_later_blocks(self.record_start / BLOCK_SIZE + 1)? {
					return Err(Error::IndexGap {
						segment_id: self.log_number,
						offset: at,
					});
				}
				// The look-ahead reads at positions of its own. Where such a read moves the cursor
				// of the file (Windows), the next block is still read from where this one ended.
				self.file
					.seek(SeekFrom::Start(self.end_of_buffer_offset as u64))
					.map_err(|e| physical(&format!("reading ahead failed: {e}")))?;
				self.buffer_offset = self.buffer_end;
				continue;
			}

			let fits = length <= self.buffer_remaining();
			let data =
				self.buffer.get(self.buffer_offset..self.buffer_offset + length).filter(|_| fits);
			let checksum_holds =
				data.is_some_and(|data| calculate_crc32(&[type_byte], data) == crc);

			// A sealed segment holds batches and nothing else once its header is read.
			let is_batch_fragment = [
				RecordType::Full as u8,
				RecordType::First as u8,
				RecordType::Middle as u8,
				RecordType::Last as u8,
			]
			.contains(&type_byte);
			if !is_batch_fragment {
				return Err(if checksum_holds {
					Error::Unexpected {
						segment_id: self.log_number,
						offset: at,
						what: "a record of a kind that a sealed segment does not hold",
					}
				} else {
					physical("invalid record type")
				});
			}
			if !fits {
				return Err(physical("bad record length - exceeds block boundary"));
			}
			if !checksum_holds {
				return Err(physical("checksum mismatch"));
			}

			let record_type = RecordType::from_u8(type_byte)?;
			if validate_record_type(record_type, fragment_index).is_err() {
				return Err(Error::Unexpected {
					segment_id: self.log_number,
					offset: at,
					what: "a record out of sequence",
				});
			}

			if let Some(data) = data {
				self.rec.extend_from_slice(data);
			}
			self.buffer_offset += length;
			if record_type == RecordType::Last || record_type == RecordType::Full {
				break;
			}
			fragment_index += 1;
		}

		// The sealed bytes are all there and each fragment passed its checksum. Whether they are
		// what was written is for the tag to say, and nothing is decompressed, decoded or
		// trusted before it does.
		let at = self.record_start as u64;
		let Some(segment) = self.sealed.as_mut() else {
			return Err(Error::Unexpected {
				segment_id: self.log_number,
				offset: at,
				what: "a batch before the header of the segment",
			});
		};
		segment.index = segment.index.saturating_add(1);
		let context = sealed::record_context(segment.index, segment.compression);
		let plain_len = segment.cipher.open_suffix(&context, &mut self.rec)?.len();
		self.rec.truncate(plain_len);

		if segment.compression == CompressionType::Lz4 {
			// It authenticated, so what does not decompress is what a writer of the segment wrote.
			self.rec = sealed::decompress(&self.rec).map_err(|_| Error::Unexpected {
				segment_id: self.log_number,
				offset: at,
				what: "a batch that authenticated does not decompress",
			})?;
		}
		Ok(())
	}

	/// Reads the header record of a sealed segment, which must be the first record of the file, and
	/// authenticates the segment under the key it names.
	///
	/// A file with nothing in it is the end of a log that has no records: a crash right after the
	/// segment was created leaves one, and it holds nothing that could be lost. A file that ends
	/// inside the header, or whose header is zeroed or fails its checksum, is damage of the kind a
	/// crash during the creation of the segment leaves. A header that passes its checksum and does
	/// not open is never damage: it is a key, a database, a segment number or a format that this
	/// reader cannot use, and a first record that is not a header is a plaintext segment.
	fn read_segment_header(&mut self) -> Result<()> {
		let Some(context) = self.context.encryption().cloned() else {
			return Err(EncryptionError::NotConfigured.into());
		};

		self.parsed_length = None;
		while !self.header_in_buffer()? {}

		let (crc, length, type_byte) = self.parse_header();
		let length = usize::from(length);
		self.parsed_length = Some(length);
		match type_byte {
			t if t == RecordType::SegmentHeader as u8 => {}
			t if t == RecordType::Empty as u8 => {
				return Err(physical("zeros where the header of the segment should be"));
			}
			// The first record of a plaintext segment, or the record of its compression.
			1..=4 | 9 => return Err(EncryptionError::PlaintextInEncryptedDb.into()),
			_ => return Err(EncryptionError::UnsupportedVersion.into()),
		}
		if length > self.buffer_remaining() {
			return Err(physical("bad record length - exceeds block boundary"));
		}
		let Some(payload) = self.buffer.get(self.buffer_offset..self.buffer_offset + length) else {
			return Err(physical("bad record length - exceeds block boundary"));
		};
		if calculate_crc32(&[type_byte], payload) != crc {
			return Err(physical("checksum mismatch"));
		}

		let (cipher, compression) = sealed::open_header(&context, self.log_number, payload)?;
		self.buffer_offset += length;
		self.compression_type = compression;
		self.sealed = Some(SealedSegment {
			cipher,
			compression,
			index: 0,
		});
		Ok(())
	}

	/// Whether records that pass their checksum follow the damage that was just found. A tear that
	/// a crash leaves has nothing behind it, so what follows it is not one: data was lost from the
	/// middle, or someone cut into the segment.
	///
	/// Two places are looked at: where the next record of the same block would begin, if the
	/// header of the record that failed could be read, and the start of every block after it. A
	/// record starts every block, a continuation of the one before it or a record of its own.
	///
	/// Reads through its own positions and leaves the reader as it was.
	fn records_follow(&self) -> Result<bool> {
		if let Some(length) = self.parsed_length {
			let next = self.record_start + WAL_RECORD_HEADER_SIZE + length;
			if self.valid_record_at(next)? {
				return Ok(true);
			}
			// The header record of a sealed segment has a length that is always the same, which is
			// where the first batch is even if the length that was read is not to be believed.
			if self.record_start == 0 && self.valid_record_at(sealed::HEADER_RECORD_LEN)? {
				return Ok(true);
			}
		}
		self.valid_record_in_later_blocks(self.record_start / BLOCK_SIZE + 1)
	}

	/// Whether a physical record that passes its checksum starts a block from `first_block` on.
	fn valid_record_in_later_blocks(&self, first_block: usize) -> Result<bool> {
		let size = self.file_size()?;
		let mut at = (first_block as u64).saturating_mul(BLOCK_SIZE as u64);
		while at < size {
			if self.valid_record_at(at as usize)? {
				return Ok(true);
			}
			at = at.saturating_add(BLOCK_SIZE as u64);
		}
		Ok(false)
	}

	fn file_size(&self) -> Result<u64> {
		VfsFile::size(&self.file).map_err(|e| physical(&format!("reading ahead failed: {e}")))
	}

	/// Whether a physical record of a batch (a full record or a fragment of one) that passes its
	/// checksum starts at the file offset `at`, and lies within its block.
	fn valid_record_at(&self, at: usize) -> Result<bool> {
		let room = BLOCK_SIZE - at % BLOCK_SIZE;
		if room < WAL_RECORD_HEADER_SIZE || (at as u64) >= self.file_size()? {
			return Ok(false);
		}
		let mut bytes = vec![0u8; room];
		let read = VfsFile::read_up_to(&self.file, at as u64, &mut bytes)
			.map_err(|e| physical(&format!("reading ahead failed: {e}")))?;
		let Some((head, rest)) =
			bytes.get(..read).and_then(|got| got.split_first_chunk::<WAL_RECORD_HEADER_SIZE>())
		else {
			return Ok(false);
		};
		let crc = u32::from_be_bytes([head[0], head[1], head[2], head[3]]);
		let length = usize::from(u16::from_be_bytes([head[4], head[5]]));
		let kind = head[6];
		let is_batch_fragment = (RecordType::Full as u8..=RecordType::Last as u8).contains(&kind);
		Ok(is_batch_fragment
			&& rest.get(..length).is_some_and(|payload| calculate_crc32(&[kind], payload) == crc))
	}
}

#[cfg(all(test, not(target_arch = "wasm32")))]
mod tests {
	use std::fs::File;
	use std::io::{BufReader, Read, Write};
	use std::vec::Vec;

	use tempdir::TempDir;
	use test_log::test;

	use super::*;
	use crate::wal::manager::Wal;
	use crate::wal::{Options, SegmentRef};

	// BufferReader does not return EOF when the underlying reader returns 0 bytes
	// read.
	       
	                              
                                                  
                                                                       

                                                   
                                                   
                                                                       
                                                               
             

                                              
                                                               
                                            

                       
                                 
                                                                           

                         
                                                   

                                          
                                  
                                                                           
                                                          
                                                      

                                                
                                    
                                                                           
                                                          
  

	       
	                   
                              
                                                                       
                                
                                                                             

                                                    
                                              
                                                 
                                     

              
                                                                                       
                                   

                                                                           
                                     

                                                      
                                     

                                                      
                               

                                                      
                                  
  

	       
	                             
                                           
                                                                       

                                                              
                                                                           

                      

                                           
                          

                           
                                                                            
                           
                      
   

                                 
                                   

                                                                                       
                                   

                                       
                
                           
                                                                        
                                      

                                            
                                       
           
    
   

                             
  

	                                                   
	   
	                                                                       
	                                                                        
	                                                                           
	                                                          
	       
	                                    
                                                                       
                                
                                                                             

                                                             
                                                                               
                                                            
                                                                                
                                                                             
                                                                        
                         
                       
                                                                           

                                
                                                                                  
                                             
   
                                     

                                                                                  
        
                                                                                       
                                   

                                                                           
                                     

                    
                                           
                                                                          
              
   
                                                                                      
  

	                                                                     
	       
	                                    
                                                                       
                                
                                                                             

                                                                 
                                                
                                                                                       
                                                               

                               
                                                                 

                                     

              
                                                                                       
                                   

                                                                           
                                     

                                                                   
                                            
                               

                                                                   
                                     
  

	// ==================== Bug Detection Tests ====================

	                                                               
	                                                             
	       
	                                    
                                                                       
                                
                                                                             

                                                                   
                                             
                                     

                                                                                       
                                   

                                                                           
                                     

                                                           
                           

                                                            
                                     
             
          
                                       
                                        
    
  

	                                                                            
	       
	                                
                                                                       
                                
                                                                             

                           
                                                           
                                                             
                                                        
                                     

                                                                                       
                                   

                                                                           
                                     

                                                           
                                                           
                                                           

                                                    
                                                     
                                                      
                                                     

                                        
                                                      
                                                      
  

	                                                              
	       
	                                  
                                                                       
                                
                                                                             

                                                   
                        
                 
                                                                                  
                                             
   
                                     

                                                                                       
                                   

                                                                           
                                     

                             
                    
                                                
                                       
                                                                                           
                                                  
                                                                                
                                                                    
                        
              
   
                       
  

	                                                          
	       
	                                       
                                                                       
                                                   

                                                 
   
                                                                        

                                                     
                                                    
                                       
                                                            
                                                                             

                                                                            
                                 
                                                                                            
                                                         
                    
              
         
                                    
                
                        
     
   

                                                               
                                     

                                 
                             
                                                                      
  

	                                                                          
	       
	                                      
                                                        

                                                                       
                                                   
                                                                   
                                                                  

                  
                                                                                     

                                                        
                                                 
                                                           
                                        
                                                                   

                                                         
                                                                

                                        

                         
                                                               
                                     

                                                                       
                                              
                                                                            

                                                                        
                                 
                                                                                
                                                                        
  

	/// Helper to write a raw WAL record directly to file.
	fn write_raw_record(file: &mut File, crc: u32, length: u16, record_type: u8, data: &[u8]) {
		file.write_all(&crc.to_be_bytes()).unwrap();
		file.write_all(&length.to_be_bytes()).unwrap();
		file.write_all(&[record_type]).unwrap();
		file.write_all(data).unwrap();
	}

	/// Helper to calculate CRC for a record.
	fn calc_crc(record_type: u8, data: &[u8]) -> u32 {
		use crate::wal::calculate_crc32;
		calculate_crc32(&[record_type], data)
	}

	// ==================== Helper Functions ====================

	/// Construct a Vec<u8> of the specified length made out of the supplied
	/// partial string.
	fn big_string(partial: &str, n: usize) -> Vec<u8> {
		let mut result = Vec::with_capacity(n);
		let partial_bytes = partial.as_bytes();
		while result.len() < n {
			let remaining = n - result.len();
			let to_copy = std::cmp::min(remaining, partial_bytes.len());
			result.extend_from_slice(&partial_bytes[..to_copy]);
		}
		result
	}

	/// Construct a string from a number (e.g., "42.")
	fn number_string(n: i32) -> String {
		format!("{}.", n)
	}

	/// Return a skewed potentially long string for random testing.
	fn random_skewed_string(i: i32, max_len: usize) -> Vec<u8> {
		// Use a simple deterministic "random" based on i
		let skewed_len = ((i as usize * 17) % max_len).max(1);
		big_string(&number_string(i), skewed_len)
	}

	/// Set a byte at the given offset in data.
	fn set_byte(data: &mut [u8], offset: usize, value: u8) {
		data[offset] = value;
	}

	/// Fix the checksum after modifying a record.
	fn fix_checksum(data: &mut [u8], header_offset: usize, payload_len: usize) {
		use crate::wal::calculate_crc32;
		// CRC is calculated over type_byte + payload
		let type_byte = data[header_offset + 6];
		let payload_start = header_offset + WAL_RECORD_HEADER_SIZE;
		let payload_end = payload_start + payload_len;
		let crc = calculate_crc32(&[type_byte], &data[payload_start..payload_end]);
		data[header_offset..header_offset + 4].copy_from_slice(&crc.to_be_bytes());
	}

	// ==================== Basic Tests ====================

	                                           
	       
	            
                                                                       
                                                   

                         
                                                        

                                                               
                                     

                              
                             
                                                          
  

	                                               
	       
	                                  
                                                                       
                                
                                                                             

                           
                                                 
                                                 
                                                 
                                                   
                                     

                                                                                       
                                   
                                                                           
                                     

                                                          
                           

                                                          
                           

                                                          
                           

                                                           
                            

                                                       
  

	                                                      
	       
	                  
                                                                       
                                
                                                                             

                                                               
                           
                           
                               
                                                       
   
                                     

                                                                                       
                                   
                                                                           
                                     

                           
                                   
                                                                                        
                                                                  
   

                                                       
  

	                                                    
	       
	                    
                                                                       
                                
                                                                             

                                
                                           
                                          

                                                   
                                                     
                                                   
                                     

                                                                                       
                                   
                                                                           
                                     

                                                            
                          

                                                             
                           

                                                            
                          

                                                       
  

	                                         
	       
	                  
                                                                       
                                
                                                                             

                        
                                     

                               
                                        
                           
                                               
                                       
                                             
   
                                     

                         
                                                                                       
                                   
                                                                           
                                     

                                                            
                                                                                        
                                                       
   

                                                       
  

	// ==================== Block Boundary Tests ====================

	                                                                          
	       
	                       
                                                                       
                                
                                                                             

                                                                      
                                            
                                                     
                                     
                                                  
                                      

                                                    
                                                                                  
                                                 
                                     

                                                                                       
                                   
                                                                           
                                     

                                                          
                             

                                                            
                         

                                                          
                           

                                                       
  

	                                                               
	       
	                        
                                                                       
                                
                                                                             

                                                  
                                      

                                                    
                                                 
                                     

                                                                                       
                                   
                                                                           
                                     

                                                          
                             

                                                          
                           

                                                       
  

	                                                                         
	       
	                    
                                                                       
                                
                                                                             

                                                                         
                                                      
                                      

                                                    
                                                                                  
                                                 
                                     

                                                                                       
                                   
                                                                           
                                     

                                                          
                             

                                                            
                         

                                                          
                           

                                                       
  

	                                                      
	       
	                  
                                                                       
                                
                                                                             

                                                       
                                                      
                                      

                                                    
                                     

                                                                                       
                                   
                                                                           
                                     

                                                          
                             

                                                       
  

	// ==================== Corruption Detection Tests ====================

	                                            
	       
	                      
                                                                       
                                                   

                                     
   
                                                                        
                     
                                            
                                          
                                                                           
   

                                                               
                                     

                             
                                                            
  

	                                                   
	       
	                                
                                                                       
                                                   

                                                        
   
                                                                        

                           
                     
                                 
                                         
                                                                          

                                                        
                                      
   

                                                               
                                     

                                    
                                                          
                           

                            
                                                                           
  

	                                      
	       
	                 
                                                                       
                                                   

                                         
   
                                                                        
                     
                                 
                                         
                                                       
                                                            
   

                                                               
                                     

                             
                                                       
  

	                                  
	       
	                        
                                                                       
                                                   

                                         
   
                                                                        
                         
                                 
                                         
                                  
                                      
                                                                              
   

                                                               
                                     

                             
                                                              
  

	                                                                     
	   
	                                                                         
	                                                                            
	                                                                
	   
	                                                                         
	                                                                     
	       
	                          
                                                                       
                                
                                                                             

                                       
                   
                          
                                                                  
                                    
                                               
                                               

                                                    
                                                    
                                                         
                                     

                                                                  
                                                                                       
                                   
                                         

                                                                     

                                       
                                              
                           
                        
    
   
                                                               

                                  
                                                              
                                     

                                                    
                                                  
                                           
                                    
   

                                                                  
                                                     
                                                                       
                                            
                                                      
                                                
                                                                
                                                                

                                    
                                    
                                    
                 
                                
                                                                                         
                                                                                         
                                                

                                                                            
                 
           
                                          
                                                                                  
      
                
     

                                                                            
           
                                                                             
                                                                    
      
                 
                    
                   
     
   

                                                     
                                                            
                                                                   

                                    
            
                                                            
                      
                
    
  

	// ==================== Fragment Sequencing Tests ====================

	                                                              
	   
	                                                                      
	                                                                       
	           
	       
	                             
                                                                       
                                                   

   
                                                                        

                                                
                               
                       
                                               
                                                                                       

                                                                  
                                       
                         
                                                 
                                                                                         

                                               
                             
                                              
                                                                                     
   

                                                               
                                     

                                          
                                                                   
                                                                 

                                                         
                             
                                                                   
  

	                                                          
	   
	                                                                   
	                                                                     
	       
	                           
                                                                       
                                                   

   
                                                                        

                                                
                               
                       
                                               
                                                                                       

                                                                       
                                   
                       
                                             
                                                                                   

                                               
                             
                                              
                                                                                     
   

                                                               
                                     

                                          
                                                                   
                                                                 

                                                       
                             
                                                                 
  

	                                                                    
	   
	                                                                        
	                                                                        
	         
	       
	                           
                                                                       
                                
                                                                             

                                                                              
                     
                                                             
                                                       
                                                     
                                     

                                                             
                                                                                       
                                   
                                         

                                                                     
                                                     
                                     
                                                          
                                                               

                                                              
                                     

                                                                        
                                                   
                             
                                                                        
  

	                                                         
	   
	                                                                         
	                                                                     
	             
	       
	                   
                                                                       
                                
                                                                             

                               
                                                               

                                                                             
                   
                                                     
                                                        

                                     
                                                           
                                     

                                                                      
                                                                                       
                                   
                                         

                                                                      
                                                                             
                                                                                
                                                                              
             
                                                                 
                                                                                        
                               
                                                                                     

                                                              
                                     

                                          
                                                                            
                                                                          

                                                           
                             
                                                                            
  

	                                         
	   
	                                                                       
	                                                
	       
	                   
                                                                       
                                
                                                                             

                               
                                                               

                                                                    
                                                     
                                                        

                                     
                                                           
                                     

                           
                                                                                       
                                   
                                         

                                                                      
                                     

                                                                               
                                                      
                                                                                     

                                                              
                                     

                                          
                                                                            
                                                                          

                                                                                
        
                             
                                                      
                                                               
                
                     
                                           
                                                                          
                                           
                                
                                                                   
    
              
                                                    
    
   
  

	// ==================== Compression Tests ====================

	                                     
	       
	                        
                                                                       
                                                                       
                                                                             
                                     

                                                                                       
                                   
                                                                           
                                     

                                                                 
                             
                                                                     
  

	                                         
	       
	                             
                                                                       
                                                                       
                                                                             

                                                 
                                                 
                                                 
                                                   
                                     

                                                                                       
                                   
                                                                           
                                     

                                                          
                           

                                                          
                           

                                                          
                           

                                                           
                            

                                                       
  

	                                                     
	       
	                                
                                                                       
                                                                       
                                                                             

                                
                                                                              
                                                                        

                                                   
                                                     
                                                   
                                     

                                                                                       
                                   
                                                                           
                                     

                                                            
                          

                                                             
                           

                                                            
                          

                                                       
  

	// ==================== FALSE POSITIVE TESTS ====================
	// These tests verify valid data is NEVER incorrectly marked as corrupt.
	// The original bug was a false positive at ~6MB in a 33MB WAL file.

	                                             
	                                                                        
	                                                                          
	                        
	       
	                                          
                                                                       

                                                      
                                                                        
                       
                                
                        

                                  
                                 
                                                                              
                                    
                                                
                                                                                     
                                              
    
                                      
   

                                                             
                                                                                       
                                   
                                                                           
                                     

                    
                                                
              
               
                
                                                                                  
          
           
                
              
     
              
   
             
         
                                      
                                                                  
                                      
        
    
  

	                                                               
	                                                                         
	                                                          
	       
	                                           
                                                                       

                                                                   
                                                                             
                       
                                                
                                 

                            
                                                                  

        
                                 
                                                                              

                                    
                       
                                                                                
                                              
    
                                      
                                        

                                                                              
                                            
          
    
   

                                                                        
                                                         
                                     

                    
                             
                                                
              
               
                
                                                            
          
           
               
     
                        
              
   

             
                        
                                                                  
                       
    
  

	                                                                          
	                                                                    
	       
	                                    
                                                                            
                                                   
                                                   

                                                     
                                                                        
                                 
                                                                              

                                                       
                                                                             
                                            
                              
                                                                      

                                                   
                                                                

                                      
                            
                                                         
                                          
                                                                            
                                     
                                              
    
                                      

                                                           
                                                                                        
                                    
                                                                            
                                      

                                                          
                               
            
                    
                                                                     
       
                      
                 
      
                                    
               
                    
                                                
                        
      
    
   
  

	                                                                       
	                                                         
	       
	                                                   
                                                                       
                                
                                                                             

                                                                              
            
                            
                            
                                                                 
       
    

                                        

                                                       
                   
                                                    
                                                                           
                                       
                                             
   
                                     

                                                          
                                                                                       
                                   
                                                                           
                                     

                                                            
                              
           
                   
                                                                       
      
                  
     
                                   
                                                                        
                                                            
   
  

	                                                                    
	             
	       
	                                         
                                                                       

                                        

                                                                         
                       
                                 
                                                                              

                                                     
                                      
                            
                                                                           
                                             
                                                         

                                 
                   
                                 
                             
                                                                               
                                              
                                                          
    

                                      
   

                          
                                                                                       
                                   
                                                                           
                                     

                                                            
                              
           
                   
                                                        
      
                   
                
     
                                   
                                                       
   
  

	                                                                          
	       
	                                   
                                                                       

                                                                           
                                                           

                                        

                                                     
                       
                                 
                                                                              

                               
                                                                                           
                                       
                                                       

                                                                     
                                                                                           
                                             
                                                         

                                      
   

                          
                                                                                       
                                   
                                                                           
                                     

                                                            
                              
           
                   
                                                                           
      
                   
                
     
                                   
                                                       
   
  

	                                                        
	       
	                                                     
                                                                       

                                                                               
                       
                                
                       

                                  
                                                                        
                                                                              
                                    
                                                
                                                                                     
                                              
    
                                      
   

                                                             
                                                                                       
                                   
                                                                           
                                     

                    
                                                
              
               
                
                                                                             
          
          
     
              
   
             
         
                                      
                                                                    
                                     
    
  

	                                                                            
	                                                                            
	       
	                                  
                                                                           
                      
     
     
     
     
     
       
        
                  
                  
                    
                  
                  
                  
                  
    

                                       
                                                                        

                                                                               
    
                                  
                                                                               

                                                       
                                    
                           
                                                              
                          
                        
                                                                          
                                               
                                                            
                     
     
                                       
    

                                              
                                             
    
                                  
                                                                               

                                     
               
                         
                                                                
                                                
          
       
                
                                       
    

                                                                         
                                                                                        
                                    
                                                                            
                                      

                                
                                            
                                                             
                                            
                                               
                                                                              
                                 
              
                      
                                                                      
                     
            
        
                                      
                                 
      
           
     
    
   
  
}
