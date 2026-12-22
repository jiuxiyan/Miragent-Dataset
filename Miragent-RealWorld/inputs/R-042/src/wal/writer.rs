use std::io;
use std::sync::Arc;

use crc32fast::Hasher;
use lz4_flex::block::{compress_into, get_maximum_output_size};

use super::{
	sealed,
	segment_held,
	sync_poisoned,
	BufferedFileWriter,
	CompressionType,
	Error,
	IOError,
	RecordType,
	Result,
	SyncGate,
	WritableFile,
	BLOCK_SIZE,
	HEADER_SIZE,
};
use crate::tde::{FileCipher, TAG_LEN};

/// What a writer of a sealed segment seals its batches with.
struct Sealer {
	/// The cipher of the segment. It cannot be cloned, and no other cipher of the segment can
	/// seal: the key is made for one writer.
	cipher: FileCipher,

	/// The index of the next batch of the segment, which is also the position it is sealed at. It
	/// moves on before a batch is sealed and is never given back, whatever happens to the batch.
	next_index: u64,
}

/// Writer for WAL records.
pub struct Writer {
	/// The underlying buffered file writer.
	dest: BufferedFileWriter,

	/// Current offset within the current block (0 to BLOCK_SIZE).
	block_offset: usize,

	/// If true, writes are not automatically flushed. User must call
	/// write_buffer().
	manual_flush: bool,

	/// The compression type to use for records.
	compression_type: CompressionType,

	/// Set when an append failed. The writer then refuses appends until it is
	/// replaced, which a rotation does. A failed fsync is tracked by the file's
	/// `SyncGate` instead, because the fsyncs outside the WAL lock record it too.
	poisoned: bool,

	/// Set on the writer that replaces a segment whose fsync failed: the segments below this
	/// number hold records of unknown durability, so the writer refuses every append and sync
	/// until the memtables tagged with them are in tables and the hold is released.
	held: Option<u64>,

	/// What seals the batches of the segment, if the segment is sealed.
	sealer: Option<Sealer>,

	/// Set when an append failed and the segment could not be cut back to its last whole record,
	/// so that it may hold the start of a record, or whole records that were never acknowledged.
	uncut: bool,
}

impl Writer {
	/// Creates a new Writer for the given buffered file writer.
	///
	/// # Parameters
	/// - `dest`: The buffered file writer to write records to.
	/// - `manual_flush`: If true, user must call write_buffer() to flush.
	/// - `compression_type`: The compression type to use.
	pub fn new(
		dest: BufferedFileWriter,
		manual_flush: bool,
		compression_type: CompressionType,
		block_offset: usize,
	) -> Self {
		Self {
			dest,
			block_offset,
			manual_flush,
			compression_type,
			poisoned: false,
			held: None,
			sealer: None,
			uncut: false,
		}
	}

	/// Starts a sealed segment on the new, empty file behind `dest`: writes its header record, and
	/// makes it durable before the writer is returned, so that no batch is appended, and none can
	/// be acknowledged, to a segment whose header may not survive a crash.
	///
	/// `header` and `cipher` come from `sealed::new_header`, which draws the salt: a segment never
	/// reuses one. If anything here fails the file is the caller's to dispose of; nothing was
	/// sealed under its key.
	pub(crate) fn start_sealed(
		dest: BufferedFileWriter,
		header: &[u8; sealed::HEADER_PAYLOAD_LEN],
		cipher: FileCipher,
		compression_type: CompressionType,
	) -> Result<Self> {
		let mut writer = Self::new(dest, false, compression_type, 0);
		writer.sealer = Some(Sealer {
			cipher,
			next_index: sealed::FIRST_INDEX,
		});
		writer.emit_physical_record(RecordType::SegmentHeader, header)?;
		writer.write_buffer()?;
		writer.dest.sync()?;
		Ok(writer)
	}

	/// Whether the segment is sealed and an append failed in it without the segment being cut back,
	/// so that it may end in damage that records acknowledged after it would sit behind.
	pub(crate) fn left_uncut(&self) -> bool {
		self.sealer.is_some() && self.uncut
	}

	                                                           
	            
	                                        
                            
  

	                                                                              
	            
	                                                
                                                      
  

	                                                                                            
	                                 
	            
	                                                     
                                              
                             
   
  

	                                                                                          
	            
	                                                          
                                                                  
  

	                                                               
	                                            
	            
	                                                     
                                
  

	                                                           
	                                         
	            
	                                           
                         
  

	                                                                             
	            
	                                           
                          
  

	/// Whether an fsync of the segment failed. The writer then refuses every append and sync.
	pub(crate) fn sync_failed(&self) -> bool {
		self.dest.sync_failed()
	}

	/// Whether an append or an fsync of the segment failed, so that only a replacement of the
	/// writer lets commits through.
	pub(crate) fn is_poisoned(&self) -> bool {
		self.poisoned || self.dest.sync_failed()
	}

	/// Holds the writer: it refuses every append and sync until `release_hold`, because the
	/// segments below `below` are not all in tables.
	pub(crate) fn hold(&mut self, below: u64) {
		self.held = Some(below);
	}

	/// The segment number below which everything must be in tables for the hold to end.
	pub(crate) fn held(&self) -> Option<u64> {
		self.held
	}

	/// Ends the hold.
	pub(crate) fn release_hold(&mut self) {
		self.held = None;
	}

	/// The gate every fsync of the segment goes through.
	pub(crate) fn sync_gate(&self) -> Arc<SyncGate> {
		self.dest.gate()
	}

	/// Adds a record to the WAL.
	///
	/// The record is automatically fragmented if it doesn't fit in the current
	/// block. If manual_flush is false, the data is automatically flushed to
	/// disk.
	///
	/// # Parameters
	/// - `slice`: The data to write.
	///
	/// # Returns
	/// - Ok(()) if successful.
	/// - Err if an I/O error occurs.
	pub fn add_record(&mut self, slice: &[u8]) -> Result<()> {
		if self.sealer.is_some() {
			return self.add_sealed(slice, &[slice.len()]);
		}
		let compressed = self.compress_records(slice, &[slice.len()])?;
		let slice = compressed.as_ref().map_or(slice, |(blocks, _)| &blocks[..]);
		self.guard_append(|writer| writer.write_record(slice))
	}

	/// Adds several records, `buf[ends[i - 1]..ends[i]]` being record `i` (`ends[-1]` is 0),
	/// each framed exactly as `add_record` frames it, with one flush for all of them.
	///
	/// All or nothing: if any step fails the whole call counts as one failed append, so
	/// `guard_append` cuts the segment back to where it was before the first record and
	/// poisons the writer. A record of the group that was already complete is cut off too,
	/// because none of the group was acknowledged.
	///
	/// The caller guarantees that every record is non-empty and that `ends` is increasing and
	/// within `buf`.
	///
	/// A record that cannot be compressed, for want of memory or because it is too long for an LZ4
	/// block, fails the call before anything is appended: the segment is untouched and the writer
	/// is not poisoned.
	pub fn add_records(&mut self, buf: &[u8], ends: &[usize]) -> Result<()> {
		if self.sealer.is_some() {
			return self.add_sealed(buf, ends);
		}
		let compressed = self.compress_records(buf, ends)?;
		let (buf, ends) =
			compressed.as_ref().map_or((buf, ends), |(blocks, ends)| (&blocks[..], &ends[..]));
		self.guard_append(|writer| {
			// Every append ends in a flush, so the file length is known and the segment can be
			// cut back to it. Checked once the writer is known not to be poisoned: a failed
			// cut can leave bytes in the buffer, and that must be an error, not a panic.
			debug_assert!(writer.dest.is_flushed());
			let mut start = 0;
			for &end in ends {
				writer.write_record_unflushed(&buf[start..end])?;
				start = end;
			}
			if !writer.manual_flush {
				writer.write_buffer()?;
			}
			Ok(())
		})
	}

	/// Adds batches to a sealed segment, `buf[ends[i - 1]..ends[i]]` being batch `i`: each is
	/// compressed if the segment is, sealed as a message of its own with the next index, and the
	/// sealed records are framed and appended together, as the plaintext ones are.
	///
	/// Nothing is sealed in a writer that cannot append. A batch that cannot be compressed fails
	/// the call before an index is taken, like a plaintext one, and so does an allocation that is
	/// refused. From the first index on, every failure ends the writer: an index that was taken is
	/// never taken again, and a segment never gets a second batch under an index that a failed
	/// append may have left in the file, so the next batch goes to a segment of its own, under a
	/// salt of its own. If the append fails after the sealing, the segment is cut back as a
	/// plaintext one is, so that the batches that were not acknowledged are not in it; the indices
	/// are used up all the same.
	fn add_sealed(&mut self, buf: &[u8], ends: &[usize]) -> Result<()> {
		self.check_writable()?;
		let compressed = self.compress_records(buf, ends)?;
		let (buf, ends) =
			compressed.as_ref().map_or((buf, ends), |(blocks, ends)| (&blocks[..], &ends[..]));
		let (sealed, sealed_ends) = self.seal_records(buf, ends)?;
		self.guard_append(|writer| {
			debug_assert!(writer.dest.is_flushed());
			let mut start = 0;
			for &end in &sealed_ends {
				writer.write_record_unflushed(&sealed[start..end])?;
				start = end;
			}
			if !writer.manual_flush {
				writer.write_buffer()?;
			}
			Ok(())
		})
	}

	/// Seals the records of `buf` (`buf[ends[i - 1]..ends[i]]` being record `i`) one by one, at
	/// consecutive indices, into one buffer with where each sealed record ends.
	///
	/// The room is reserved first, exactly and fallibly, so the sealing itself allocates nothing
	/// and a refused allocation fails the call with no index taken. Every index is taken before the
	/// record is sealed with it, and a record that cannot be sealed ends the writer.
	fn seal_records(&mut self, buf: &[u8], ends: &[usize]) -> Result<(Vec<u8>, Vec<usize>)> {
		let compression = self.compression_type;
		let Some(sealer) = self.sealer.as_mut() else {
			return Err(Error::IO(IOError::new(io::ErrorKind::Other, "the segment is not sealed")));
		};

		let total = ends
			.len()
			.checked_mul(TAG_LEN)
			.and_then(|tags| tags.checked_add(buf.len()))
			.ok_or_else(record_too_long)?;
		let mut sealed = Vec::new();
		sealed.try_reserve_exact(total).map_err(|e| Error::from(io::Error::from(e)))?;
		let mut sealed_ends = Vec::new();
		sealed_ends.try_reserve_exact(ends.len()).map_err(|e| Error::from(io::Error::from(e)))?;

		let mut start = 0;
		for &end in ends {
			let index = sealer.next_index;
			sealer.next_index = index.saturating_add(1);

			let from = sealed.len();
			sealed.extend_from_slice(&buf[start..end]);
			start = end;
			let at = sealed::record_context(index, compression);
			match sealer.cipher.seal_detached(&at, &mut sealed[from..]) {
				Ok(tag) => sealed.extend_from_slice(&tag),
				Err(e) => {
					self.poisoned = true;
					return Err(e.into());
				}
			}
			sealed_ends.push(sealed.len());
		}
		Ok((sealed, sealed_ends))
	}

	fn write_record(&mut self, slice: &[u8]) -> Result<()> {
		self.write_record_unflushed(slice)?;

		// Flush if not in manual mode
		if !self.manual_flush {
			self.write_buffer()?;
		}

		Ok(())
	}

	/// Frames `data`, compressed already if the segment is, into the buffer without flushing it.
	/// Everything else that makes a record what it is on disk happens here: fragmentation,
	/// padding and the headers, so a group of records can only ever be framed the way a single
	/// one is.
	fn write_record_unflushed(&mut self, data: &[u8]) -> Result<()> {
		let mut ptr = data;
		let mut begin = true;

		// Fragment the record if necessary and emit it
		while begin || !ptr.is_empty() {
			// Switch to new block if less than HEADER_SIZE bytes remain
			self.maybe_switch_to_new_block()?;

			// Calculate how much data fits in the current block
			let avail = BLOCK_SIZE - self.block_offset - HEADER_SIZE;
			let fragment_length = ptr.len().min(avail);
			let fragment = &ptr[..fragment_length];

			// Determine record type
			let is_end = fragment_length == ptr.len();
			let record_type = if begin && is_end {
				RecordType::Full
			} else if begin {
				RecordType::First
			} else if is_end {
				RecordType::Last
			} else {
				RecordType::Middle
			};

			// Write the physical record
			self.emit_physical_record(record_type, fragment)?;

			// Advance pointer
			ptr = &ptr[fragment_length..];
			begin = false;
		}

		Ok(())
	}

	/// The records of `buf` (`buf[ends[i - 1]..ends[i]]` being record `i`) as the bytes that go
	/// into the segment: one LZ4 block per record, joined, with where each ends, if the segment
	/// is compressed. `None` if it is not, and the caller's own bytes go in as they are.
	///
	/// A separate step, done before an append is guarded, so that a failure here cannot poison
	/// the writer. The room for every block is reserved at once and exactly, and fallibly, so the
	/// blocks themselves cannot abort the process (`lz4_flex` still allocates its small hash
	/// table for each record). A record that an LZ4 block cannot describe is an error.
	fn compress_records(
		&self,
		buf: &[u8],
		ends: &[usize],
	) -> Result<Option<(Vec<u8>, Vec<usize>)>> {
		if self.compression_type != CompressionType::Lz4 {
			return Ok(None);
		}

		let records = || {
			ends.iter().scan(0, |start, &end| {
				let record = &buf[*start..end];
				*start = end;
				Some(record)
			})
		};
		let mut capacity = 0usize;
		for record in records() {
			let (_, block) = lz4_block_size(record.len()).ok_or_else(record_too_long)?;
			capacity = capacity.checked_add(block).ok_or_else(record_too_long)?;
		}
		let mut blocks = Vec::new();
		blocks.try_reserve_exact(capacity).map_err(|e| Error::from(io::Error::from(e)))?;
		let mut block_ends = Vec::new();
		block_ends.try_reserve_exact(ends.len()).map_err(|e| Error::from(io::Error::from(e)))?;

		for record in records() {
			// Into the room reserved above, so nothing here allocates.
			push_lz4_block(&mut blocks, record)?;
			block_ends.push(blocks.len());
		}
		Ok(Some((blocks, block_ends)))
	}

	/// Adds a compression type record at the start of the WAL.
	///
	/// This should be called before any data records are written.
	pub fn add_compression_type_record(&mut self) -> Result<()> {
		self.guard_append(|writer| writer.write_compression_type_record())
	}

	fn write_compression_type_record(&mut self) -> Result<()> {
		// Should be the first record
		if self.block_offset != 0 {
			return Err(Error::IO(IOError::new(
				io::ErrorKind::Other,
				"Compression type record must be first",
			)));
		}

		if self.compression_type == CompressionType::None {
			return Ok(());
		}

		// Encode compression type (just the type as u8 for now)
		let data = [self.compression_type as u8];

		// Emit as SetCompressionType record
		self.emit_physical_record(RecordType::SetCompressionType, &data)?;

		if !self.manual_flush {
			self.write_buffer()?;
		}

		Ok(())
	}

	/// Writes any buffered data to the file.
	///
	/// Flushes to OS cache (fast) but does NOT fsync to disk.
	/// For durability, call sync() explicitly when needed.
	pub fn write_buffer(&mut self) -> Result<()> {
		self.dest.flush() // Fast: OS cache only, no fsync
	}

	/// Syncs data to disk (slow, durable).
	///
	/// Should be called when durability is required (e.g., transaction commit). If the fsync
	/// fails, the writer refuses every later append and sync, see `SyncGate`.
	pub fn sync(&mut self) -> Result<()> {
		if self.held.is_some() {
			return Err(segment_held());
		}
		self.dest.sync() // Slow: flush + fsync to disk
	}

	/// Closes the writer, syncing and flushing all data.
	pub fn close(&mut self) -> Result<()> {
		self.sync()?;
		self.dest.close()
	}

	/// Runs an append. If it fails, part of a record may be in the segment, and
	/// recovery stops at the first damaged record, so every record acknowledged
	/// after it would be dropped. The segment is cut back to the last complete
	/// record, and the writer refuses further appends until a rotation replaces
	/// it: a disk that failed once may fail again, and if the cut itself failed
	/// the state of the segment is unknown.
	///
	/// A segment whose fsync failed takes no append either, and neither does a held one. The
	/// refusal comes first, so it cuts nothing and poisons nothing.
	fn guard_append<T>(&mut self, append: impl FnOnce(&mut Self) -> Result<T>) -> Result<T> {
		self.check_writable()?;

		// With bytes still buffered the file is shorter than the writer's length, and
		// cutting it there would extend it.
		let last_good_len = self.dest.len().filter(|_| self.dest.is_flushed());
		let last_good_block_offset = self.block_offset;

		let result = append(self);
		if result.is_err() {
			self.poisoned = true;
			match last_good_len.map(|len| self.dest.truncate(len)) {
				Some(Ok(())) => self.block_offset = last_good_block_offset,
				Some(Err(e)) => {
					self.uncut = true;
					tracing::error!("Failed to cut a partial record off the WAL segment: {e}")
				}
				None => {
					self.uncut = true;
					tracing::error!(
						"A WAL append failed with the segment length unknown, \
						so a partial record may remain"
					)
				}
			}
		}
		result
	}

	/// Whether the writer takes an append: it is not held, no fsync of the segment failed and no
	/// append did. The refusals come in this order, and none of them touches the segment.
	fn check_writable(&self) -> Result<()> {
		if self.held.is_some() {
			return Err(segment_held());
		}
		if self.dest.sync_failed() {
			return Err(sync_poisoned());
		}
		if self.poisoned {
			return Err(Error::IO(IOError::new(
				io::ErrorKind::Other,
				"WAL writer is poisoned by an earlier failed append",
			)));
		}
		Ok(())
	}

	/// Switches to a new block if there's not enough space for a header.
	///
	/// Only pads when `leftover < HEADER_SIZE` (< 7 bytes remaining).
	/// Padding is always less than 7 bytes, which the reader discards
	/// when `buffer_remaining() < HEADER_SIZE`.
	fn maybe_switch_to_new_block(&mut self) -> Result<()> {
		let leftover = BLOCK_SIZE - self.block_offset;

		// Pad when there's not enough space for a header
		if leftover < HEADER_SIZE {
			// Pad remaining space with zeros (will be 1-6 bytes)
			const ZEROS: [u8; HEADER_SIZE] = [0u8; HEADER_SIZE];
			self.dest.append(&ZEROS[..leftover])?;
			self.block_offset = 0;
		}

		Ok(())
	}

	/// Emits a single physical record to the file.
	fn emit_physical_record(&mut self, record_type: RecordType, data: &[u8]) -> Result<()> {
		let length = data.len();
		if length > 0xffff {
			return Err(Error::IO(IOError::new(io::ErrorKind::InvalidInput, "Record too large")));
		}

		// Physical record must fit entirely in current block
		debug_assert!(
			self.block_offset + HEADER_SIZE + length <= BLOCK_SIZE,
			"Record exceeds block boundary: offset={}, header={}, data={}, block_size={}",
			self.block_offset,
			HEADER_SIZE,
			length,
			BLOCK_SIZE
		);

		// Calculate CRC correctly: CRC(type_byte || data)
		// Must match Reader's calculate_crc32 function
		let type_byte = record_type as u8;
		let mut hasher = Hasher::new();
		hasher.update(&[type_byte]); // Add type byte
		hasher.update(data); // Add data
		let crc = hasher.finalize(); // Single CRC over both

		// Write header (7-byte format)
		let mut header = [0u8; HEADER_SIZE];
		header[..4].copy_from_slice(&crc.to_be_bytes());
		header[4..6].copy_from_slice(&(length as u16).to_be_bytes());
		header[6] = record_type as u8;

		self.dest.append(&header)?;
		self.dest.append(data)?;

		self.block_offset += HEADER_SIZE + length;

		Ok(())
	}
}

/// The bytes of the length that an LZ4 block of a record starts with.
const LZ4_LEN_SIZE: usize = 4;

fn record_too_long() -> Error {
	Error::IO(IOError::new(io::ErrorKind::InvalidInput, "record is too long for an LZ4 block"))
}

/// The length that the LZ4 block of a record of `len` bytes starts with, and the most bytes the
/// block takes, that length included. `None` if the record is longer than a `u32` can say, or
/// the block would not be addressable.
fn lz4_block_size(len: usize) -> Option<(u32, usize)> {
	let prefix = u32::try_from(len).ok()?;
	// `get_maximum_output_size` multiplies `len` by 110, which would wrap where `usize` is narrow.
	let block = (len <= usize::MAX / 110).then(|| get_maximum_output_size(len))?;
	Some((prefix, block.checked_add(LZ4_LEN_SIZE)?))
}

/// Appends the LZ4 block of `record` to `blocks`: the length of the record as a little-endian
/// `u32`, which `lz4_flex::decompress_size_prepended` reads, and the compressed bytes. Allocates
/// only if `blocks` lacks room for the most the block can take.
fn push_lz4_block(blocks: &mut Vec<u8>, record: &[u8]) -> Result<()> {
	let (prefix, size) = lz4_block_size(record.len()).ok_or_else(record_too_long)?;
	let at = blocks.len();
	blocks.extend_from_slice(&prefix.to_le_bytes());
	blocks.resize(at + size, 0);
	let written = compress_into(record, &mut blocks[at + LZ4_LEN_SIZE..])
		.map_err(|e| Error::IO(IOError::new(io::ErrorKind::InvalidData, &e.to_string())))?;
	blocks.truncate(at + LZ4_LEN_SIZE + written);
	Ok(())
}

#[cfg(all(test, not(target_arch = "wasm32")))]
mod tests {
	use std::fs::File;

	use tempdir::TempDir;

	use super::*;
	use crate::wal::reader::Reader;

	       
	                        
                                               
                                                   
                                               
                                                                  

                                                                                 

                          
                                               

                          

                                       
                                                        
                              
  

	       
	                        
                                               
                                                   
                                               
                                                                  

                                                                                

                             
                                      

                 
                                 

                          
  

	       
	                         
                                               
                                                   
                                               
                                                                  

                                                                                 

                                                 
                                              
                                          

                          

                                                        
                                                  
  

	/// A record of `len` bytes that no other `index` shares and that does not compress, so a
	/// record written in the wrong place or a fragment of it repeated cannot look right by
	/// accident, and an LZ4 record is as long as it is large.
	fn payload(index: usize, len: usize) -> Vec<u8> {
		let mut x = (index as u64 + 1).wrapping_mul(0x9E37_79B9_7F4A_7C15);
		(0..len)
			.map(|_| {
				x ^= x << 13;
				x ^= x >> 7;
				x ^= x << 17;
				x as u8
			})
			.collect()
	}

	/// Record sizes on both sides of every boundary that matters: empty-ish, a header's
	/// worth, a block less its header (a record that exactly fills a block) and one byte
	/// either side, and records of several blocks.
	const SIZES: [usize; 10] = [1, 2, 7, 100, 32_760, 32_761, 32_762, 40_000, 70_000, 150_000];

	/// Filler record sizes that leave the next record starting at block offsets all over the
	/// block: near the start, mid-block, with 9 down to 7 bytes left (room for a header and
	/// little else), with each number of bytes left that is less than a header (so the next
	/// record is preceded by that much padding) and with no byte left at all.
	const FILLERS: [usize; 16] = [
		1, 6, 33, 1_000, 16_384, 32_000, 32_752, 32_753, 32_754, 32_755, 32_756, 32_757, 32_758,
		32_759, 32_760, 32_761,
	];

	/// Writes the `fillers` and then `records`, each with one `add_record`.
	fn write_one_by_one(
		path: &std::path::Path,
		compression: CompressionType,
		fillers: &[Vec<u8>],
		records: &[Vec<u8>],
	) {
		// No `close()`: every append ends in a flush, and an fsync per file is most of the time
		// the tests below take.
		let mut writer = new_writer(path, compression);
		for record in fillers.iter().chain(records) {
			writer.add_record(record).unwrap();
		}
	}

	fn new_writer(path: &std::path::Path, compression: CompressionType) -> Writer {
		let buffered_writer = BufferedFileWriter::new(File::create(path).unwrap(), BLOCK_SIZE);
		let mut writer = Writer::new(buffered_writer, false, compression, 0);
		if compression != CompressionType::None {
			writer.add_compression_type_record().unwrap();
		}
		writer
	}

	                                                                                         
	                                                                                        
	                                                                                           
	                                                                                      
	       
	                                      
                                               
                             
                                                 
                                                       
                              
                                                                        
                                                                                    
                                               
   
              
                                                                                     
                                                                            
  

	/// `records` as one buffer and the end of each record in it.
	fn join(records: &[Vec<u8>]) -> (Vec<u8>, Vec<usize>) {
		let mut buf = Vec::new();
		let mut ends = Vec::new();
		for record in records {
			buf.extend_from_slice(record);
			ends.push(buf.len());
		}
		(buf, ends)
	}

	/// Every record in `path`, the way recovery reads them.
	fn read_records(path: &std::path::Path) -> Vec<Vec<u8>> {
		let mut reader = Reader::new(File::open(path).unwrap());
		let mut records = Vec::new();
		loop {
			match reader.read() {
				Ok((record, _)) => records.push(record.to_vec()),
				Err(Error::IO(e)) if e.kind() == io::ErrorKind::UnexpectedEof => return records,
				Err(e) => panic!("{} must read end to end: {e}", path.display()),
			}
		}
	}

	/// A group written by `add_records` is the same bytes as the same records written by one
	/// `add_record` each, wherever in a block the group starts and however the records fall
	/// across block boundaries, and reads back as exactly one record per input.
	fn assert_a_group_is_framed_like_one_append_per_record(
		compression: CompressionType,
		fillers: &[usize],
	) {
		let temp_dir = TempDir::new("test").unwrap();
		let (one, grouped) = (temp_dir.path().join("one.wal"), temp_dir.path().join("group.wal"));
		// Position `i` of a group has its own payload for each size, so a record written in
		// the wrong place does not look right by accident.
		let pool: Vec<Vec<Vec<u8>>> =
			(1..=5).map(|i| SIZES.iter().map(|len| payload(i, *len)).collect()).collect();
		for (f, filler) in fillers.iter().enumerate() {
			let filler = payload(f + 100, *filler);
			for start in 0..SIZES.len() {
				for per_group in 1..=5 {
					let records: Vec<Vec<u8>> = (0..per_group)
						.map(|i| pool[i][(start + i) % SIZES.len()].clone())
						.collect();
					let at = format!(
						"{compression:?}, {} byte filler, {per_group} records from size #{start}",
						filler.len()
					);

					write_one_by_one(&one, compression, std::slice::from_ref(&filler), &records);

					let mut writer = new_writer(&grouped, compression);
					writer.add_record(&filler).unwrap();
					let (buf, ends) = join(&records);
					writer.add_records(&buf, &ends).unwrap();

					assert_eq!(
						std::fs::read(&one).unwrap(),
						std::fs::read(&grouped).unwrap(),
						"{at}: a group must not change a byte"
					);
					let mut want = vec![filler.clone()];
					want.extend(records);
					assert_eq!(read_records(&grouped), want, "{at}: one record per input");
				}
			}
		}
	}

	       
	                                                   
                                                                                       
  

	                                                                                        
	                                                                                       
	       
	                                                              
                                                      
                        
                                       
    
  

	                                                                                      
	                                                                                       
	                                                                              
	       
	                                            
                                               
                                                                            
                                   

                                                                                           
                          
                                          
   
                                                      

                                                                                          
                                            
                                                                            
                                            
                                                                         

                                                                                        
                               
                                                                          
                                 
                                                                                          
                                            
                                     
          
                                            
                                          
            
    
                                                                                    
                                                                      
  

	                                                                                          
	                                                                                          
	       
	                                             
                                                                            
               
               
                                   
              
                                                                          
                                                                               
                         
                                                         
                                             
                                                 
                                                                                 
              
           
                                             
                           
                
     
                                                                             
   
  

	                                                                                          
	                                                                
	       
	                                                                      
                                                                   
                                                                   
                                     
   
                                   
                                                         
                                
                                                                     
                                                               
                                                                      
    
   
                                          
                                                
  
}
