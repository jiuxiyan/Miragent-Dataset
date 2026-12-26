use std::fs::{self, File, OpenOptions};
use std::io::{Read, Seek, SeekFrom};
use std::path::{Path, PathBuf};
use std::sync::Arc;

use crate::batch::Batch;
use crate::error::{Error, Result};
use crate::lsm::fsync_directory;
use crate::memtable::MemTable;
use crate::wal::manager::Wal;
use crate::wal::reader::{Reader, Reporter};
use crate::wal::{
	calculate_crc32,
	get_segment_range,
	list_segment_ids,
	CompressionType,
	Error as WalError,
	RecordType,
	SegmentRef,
	WalContext,
	BLOCK_SIZE,
	HEADER_SIZE,
};

/// Detailed summary of actions taken during WAL recovery.
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct WalRecoveryReport {
	/// Number of WAL segments replayed during recovery.
	pub segments_replayed: usize,
	/// Number of valid records/batches replayed across all segments.
	pub records_replayed: usize,
	/// Number of intact records dropped due to repair/salvage.
	pub records_dropped: usize,
	/// Number of bytes trimmed from WAL segment(s).
	pub bytes_trimmed: u64,
	/// Quarantined backup files created before modifying corrupted segments.
	pub quarantined_files: Vec<PathBuf>,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub(crate) enum WalDamage {
	/// A torn tail at the end of the last segment with no valid records following it.
	TornTail {
		last_valid_offset: usize,
		file_size: u64,
	},
	/// Interior corruption: valid records follow the corruption, or corruption occurs in an older
	/// segment.
	InteriorCorruption {
		last_valid_offset: usize,
		intact_records_after: usize,
		is_last_segment: bool,
		file_size: u64,
	},
}

/// Default implementation of the Reporter trait for standard
/// recovery operations.
pub struct DefaultReporter {
	/// Count of corruption events encountered
	corruption_count: usize,
}

impl DefaultReporter {
	/// Creates a new DefaultReporter.
	pub fn new(_log_number: u64) -> Self {
		Self {
			corruption_count: 0,
		}
	}
}

impl Reporter for DefaultReporter {
	fn corruption(&mut self, bytes: usize, reason: &str, log_number: u64) {
		tracing::error!("Corruption in WAL {}: {} bytes lost - {}", log_number, bytes, reason);
		self.corruption_count += 1;
	}
}

/// Applies `batch` to `current_memtable`, handling the case where it doesn't fit.
///
/// On `Error::ArenaFull`:
/// - If `current_memtable` is already empty, the batch alone exceeds `arena_size` (this happens
///   when a live commit used the direct-to-L0 path for an oversized batch, see
///   `CoreInner::write_batch_direct_to_l0_sst`, and a crash then forces WAL replay of that same
///   batch). A dedicated memtable sized to fit exactly this batch is created and pushed to
///   `memtables` so recovery can still succeed, instead of failing hard.
/// - Otherwise, `current_memtable` is pushed to `memtables` as-is and a fresh,
///   `arena_size`-capacity memtable is created and the batch retried on it; if the batch still
///   doesn't fit on a fresh, empty memtable, the oversized-memtable fallback above is applied to it
///   instead.
///
/// Returns the memtable that should keep receiving subsequent batches for this segment
/// (either `current_memtable` unchanged, or a fresh `arena_size`-capacity replacement).
pub(crate) fn apply_batch_with_oversized_fallback(
	current_memtable: Arc<MemTable>,
	batch: &Batch,
	arena_size: usize,
	segment_id: u64,
	memtables: &mut Vec<(Arc<MemTable>, bool, u64)>,
) -> Result<Arc<MemTable>> {
	match current_memtable.add(batch) {
		Ok(()) => Ok(current_memtable),
		Err(Error::ArenaFull) => {
			if current_memtable.is_empty() {
				let needed = batch.memtable_size_estimate() as usize + 4096;
				let oversized = Arc::new(MemTable::new(needed));
				oversized.add(batch)?;
				memtables.push((oversized, true, segment_id));
				return Ok(Arc::new(MemTable::new(arena_size)));
			}

			tracing::warn!(
				"WAL segment #{:020} exceeds single memtable capacity, splitting",
				segment_id
			);
			memtables.push((Arc::clone(&current_memtable), false, segment_id));
			let fresh = Arc::new(MemTable::new(arena_size));
			match fresh.add(batch) {
				Ok(()) => Ok(fresh),
				Err(Error::ArenaFull) => {
					let needed = batch.memtable_size_estimate() as usize + 4096;
					let oversized = Arc::new(MemTable::new(needed));
					oversized.add(batch)?;
					memtables.push((oversized, true, segment_id));
					Ok(Arc::new(MemTable::new(arena_size)))
				}
				Err(e) => Err(e),
			}
		}
		Err(e) => Err(e),
	}
}

/// Replays the Write-Ahead Log (WAL) to recover recent writes.
///
/// Creates one memtable per WAL segment, matching the original design where
/// each WAL segment corresponds to one memtable.
///
/// # Arguments
/// * `wal_dir` - Path to the WAL directory
/// * `min_wal_number` - Minimum WAL number to replay (older segments are skipped)
/// * `arena_size` - Size for each memtable arena
///
/// # Returns
/// * `Ok((Some(max_seq_num), memtables))` - Memtables with their WAL numbers
/// * `Ok((None, vec![]))` - No data recovered
/// * `Err(...)` - Error during replay
pub(crate) type ReplayResult = (Option<u64>, Vec<(Arc<MemTable>, bool, u64)>);
pub(crate) type ReplayInnerResult = (Option<u64>, Vec<(Arc<MemTable>, bool, u64)>, usize, usize);

/// Replays the WAL whose segments are as `context` says, and counts what it replayed.
pub(crate) fn replay_wal_inner_with(
	context: &WalContext,
	wal_dir: &Path,
	min_wal_number: u64,
	arena_size: usize,
) -> Result<ReplayInnerResult> {
	tracing::debug!("Starting WAL recovery from directory: {:?}", wal_dir);
	tracing::debug!(
		"WAL recovery parameters: min_wal_number={}, arena_size={}",
		min_wal_number,
		arena_size
	);

	// A sealed WAL is replayed by its own code, which fails on anything that is not a tear. It
	// does not count the batches it replays.
	if context.is_sealed() {
		let (max_seq, memtables) =
			crate::wal::sealed_recovery::replay(context, wal_dir, min_wal_number, arena_size)?;
		let segments =
			memtables.iter().map(|(_, _, id)| *id).collect::<std::collections::HashSet<_>>();
		return Ok((max_seq, memtables, 0, segments.len()));
	}

	// Check if WAL directory exists
	if !wal_dir.exists() {
		tracing::debug!("WAL directory does not exist, skipping recovery");
		return Ok((None, vec![], 0, 0));
	}

	if list_segment_ids(wal_dir, Some("wal"))?.is_empty() {
		tracing::debug!("No WAL segments found, skipping recovery");
		return Ok((None, vec![], 0, 0));
	}

	// Get range of segment IDs (looking for .wal files)
	let (first, last) = match get_segment_range(wal_dir, Some("wal")) {
		Ok(range) => range,
		Err(WalError::IO(ref io_err)) if io_err.kind() == std::io::ErrorKind::NotFound => {
			tracing::debug!("WAL segment range not found, skipping recovery");
			return Ok((None, vec![], 0, 0));
		}
		Err(e) => return Err(e.into()),
	};

	// If no segments, nothing to replay
	if first > last {
		tracing::debug!("No valid WAL segment range, skipping recovery");
		return Ok((None, vec![], 0, 0));
	}

	// Determine the range of segments to replay
	let start_segment = std::cmp::max(first, min_wal_number);

	if start_segment > last {
		tracing::debug!(
			"All WAL segments already flushed (last={:020}, min_log_number={:020})",
			last,
			min_wal_number
		);
		return Ok((None, vec![], 0, 0));
	}

	tracing::debug!("Replaying WAL segments #{:020} to #{:020}", start_segment, last);

	// Track statistics
	let mut max_seq_num: u64 = 0;
	let mut total_batches_replayed = 0;
	let mut segments_processed = 0;

	// Collect memtables - one per WAL segment
	let mut memtables: Vec<(Arc<MemTable>, bool, u64)> = Vec::new();

	// Get all segments in the directory
	let all_segments = SegmentRef::read_segments_from_directory(wal_dir, Some("wal"))?;

	// Collect segments to replay in order
	let mut segments_to_replay: Vec<SegmentRef> = Vec::new();
	for segment_id in start_segment..=last {
		if let Some(seg) = all_segments.iter().find(|seg| seg.id == segment_id) {
			segments_to_replay.push((*seg).clone());
		}
	}

	// Use parallel WAL decoder if multiple segments exist
	if segments_to_replay.len() > 1 {
		return crate::wal::parallel_recovery::replay_segments_sync(
			context,
			&segments_to_replay,
			arena_size,
		);
	}

	// Process single segment in order
	for segment_id in start_segment..=last {
		// Find this segment in the list
		let segment = match all_segments.iter().find(|seg| seg.id == segment_id) {
			Some(seg) => seg,
			None => {
				tracing::warn!(
					"WAL segment #{:020} not found in range [{:020}..{:020}], skipping.",
					segment_id,
					start_segment,
					last
				);
				continue;
			}
		};

		tracing::debug!("Processing WAL segment #{:020}", segment_id);

		// Create a new memtable for this segment
		let mut current_memtable = Arc::new(MemTable::new(arena_size));

		// Open the segment file
		let file = File::open(&segment.file_path)?;
		let reporter = Box::new(DefaultReporter::new(segment_id));
		let mut reader = Reader::with_context(file, Some(reporter), segment_id, context);

		let mut batches_in_segment = 0;
		let mut last_valid_offset = 0;

		// Process each record in this segment
		loop {
			match reader.read() {
				Ok((record_data, offset)) => {
					last_valid_offset = offset as usize;
					let batch = Batch::decode(record_data)?;
					let batch_highest_seq_num = batch.get_highest_seq_num();

					if batch_highest_seq_num > max_seq_num {
						max_seq_num = batch_highest_seq_num;
					}

					batches_in_segment += 1;

					tracing::debug!(
						"Replayed batch from WAL #{:020}: seq_num={}, entries={}, offset={}",
						segment_id,
						batch_highest_seq_num,
						batch.count(),
						offset
					);

					// Apply batch to current memtable, falling back to a dedicated
					// oversized memtable if it (or a fresh replacement) can't hold it.
					current_memtable = apply_batch_with_oversized_fallback(
						current_memtable,
						&batch,
						arena_size,
						segment_id,
						&mut memtables,
					)?;
				}
				Err(WalError::Corruption(err)) => {
					tracing::error!(
						"Corrupted WAL record detected in segment {:020} at offset {}: {}",
						segment_id,
						last_valid_offset,
						err
					);
					return Err(Error::wal_corruption(
						segment_id as usize,
						last_valid_offset,
						format!("Corrupted WAL record: {}", err),
					));
				}
				Err(WalError::IO(err)) if err.kind() == std::io::ErrorKind::UnexpectedEof => {
					break; // End of this segment
				}
				Err(err) => return Err(err.into()),
			}
		}

		// Save this segment's memtable if it has data
		if !current_memtable.is_empty() {
			memtables.push((current_memtable, false, segment_id));
		}

		if batches_in_segment > 0 {
			tracing::debug!(
				"Replayed {} batches from WAL segment #{:020}",
				batches_in_segment,
				segment_id
			);
			total_batches_replayed += batches_in_segment;
			segments_processed += 1;
		}
	}

	// Return results
	let result = if max_seq_num > 0 {
		Some(max_seq_num)
	} else {
		None
	};

	tracing::debug!(
		"WAL recovery complete: {} batches across {} segments, {} memtables created, max_seq_num={:?}",
		total_batches_replayed,
		segments_processed,
		memtables.len(),
		result
	);

	Ok((result, memtables, total_batches_replayed, segments_processed))
}

                            
            
                         
                
                     
                   
                           
                                 
                                                                                        
                         
 

/// Whether the file at `path` starts the way a sealed segment does: the type of the header record
/// or the start of the encryption header that is its payload. A WAL that is not sealed has no
/// business repairing such a file, whatever else is wrong with it. A file that does not exist is
/// not one.
fn segment_looks_sealed(path: &Path) -> Result<bool> {
	let mut head = Vec::new();
	match File::open(path) {
		Ok(file) => file.take(11).read_to_end(&mut head)?,
		Err(e) if e.kind() == std::io::ErrorKind::NotFound => return Ok(false),
		Err(e) => return Err(e.into()),
	};
	Ok(crate::wal::sealed::starts_like_sealed(&head))
}

fn is_valid_batch_payload(payload: &[u8], compression: CompressionType) -> bool {
	if Batch::decode(payload).is_ok() {
		return true;
	}
	if compression == CompressionType::Lz4 {
		lz4_flex::decompress_size_prepended(payload)
			.map(|decompressed| Batch::decode(&decompressed).is_ok())
			.unwrap_or(false)
	} else {
		lz4_flex::decompress_size_prepended(payload)
			.map(|decompressed| Batch::decode(&decompressed).is_ok())
			.unwrap_or(false)
	}
}

fn try_validate_record(
	data: &[u8],
	start_offset: u64,
	pos: usize,
	compression: CompressionType,
) -> Option<usize> {
	if pos + HEADER_SIZE > data.len() {
		return None;
	}

	let abs_pos = start_offset + pos as u64;
	let offset_in_block = (abs_pos % BLOCK_SIZE as u64) as usize;

	if offset_in_block + HEADER_SIZE > BLOCK_SIZE {
		return None;
	}

	let header = &data[pos..pos + HEADER_SIZE];
	let crc = u32::from_be_bytes([header[0], header[1], header[2], header[3]]);
	let length = u16::from_be_bytes([header[4], header[5]]) as usize;
	let type_byte = header[6];

	if offset_in_block + HEADER_SIZE + length > BLOCK_SIZE
		|| pos + HEADER_SIZE + length > data.len()
	{
		return None;
	}

	let payload = &data[pos + HEADER_SIZE..pos + HEADER_SIZE + length];
	let expected_crc = calculate_crc32(&[type_byte], payload);
	if crc != expected_crc {
		return None;
	}

	if type_byte == RecordType::Full as u8 {
		if is_valid_batch_payload(payload, compression) {
			return Some(pos + HEADER_SIZE + length);
		}
		return None;
	}

	if type_byte == RecordType::First as u8 {
		let mut accumulated = payload.to_vec();
		let mut cur_pos = pos + HEADER_SIZE + length;

		loop {
			let cur_abs_pos = start_offset + cur_pos as u64;
			let cur_offset_in_block = (cur_abs_pos % BLOCK_SIZE as u64) as usize;

			let remaining_in_block = BLOCK_SIZE - cur_offset_in_block;
			if remaining_in_block < HEADER_SIZE {
				if cur_pos + remaining_in_block > data.len() {
					return None;
				}
				let padding = &data[cur_pos..cur_pos + remaining_in_block];
				if !padding.iter().all(|&b| b == 0) {
					return None;
				}
				cur_pos += remaining_in_block;
			} else if cur_pos + HEADER_SIZE <= data.len()
				&& data[cur_pos + 6] == RecordType::Empty as u8
			{
				if cur_pos + remaining_in_block > data.len() {
					return None;
				}
				cur_pos += remaining_in_block;
			}

			if cur_pos + HEADER_SIZE > data.len() {
				return None;
			}

			let frag_abs_pos = start_offset + cur_pos as u64;
			let frag_offset_in_block = (frag_abs_pos % BLOCK_SIZE as u64) as usize;
			if frag_offset_in_block + HEADER_SIZE > BLOCK_SIZE {
				return None;
			}

			let frag_header = &data[cur_pos..cur_pos + HEADER_SIZE];
			let frag_crc = u32::from_be_bytes([
				frag_header[0],
				frag_header[1],
				frag_header[2],
				frag_header[3],
			]);
			let frag_length = u16::from_be_bytes([frag_header[4], frag_header[5]]) as usize;
			let frag_type = frag_header[6];

			if frag_offset_in_block + HEADER_SIZE + frag_length > BLOCK_SIZE
				|| cur_pos + HEADER_SIZE + frag_length > data.len()
			{
				return None;
			}

			let frag_payload = &data[cur_pos + HEADER_SIZE..cur_pos + HEADER_SIZE + frag_length];
			let frag_expected_crc = calculate_crc32(&[frag_type], frag_payload);
			if frag_crc != frag_expected_crc {
				return None;
			}

			if frag_type == RecordType::Middle as u8 {
				accumulated.extend_from_slice(frag_payload);
				cur_pos += HEADER_SIZE + frag_length;
				continue;
			} else if frag_type == RecordType::Last as u8 {
				accumulated.extend_from_slice(frag_payload);
				cur_pos += HEADER_SIZE + frag_length;
				if is_valid_batch_payload(&accumulated, compression) {
					return Some(cur_pos);
				} else {
					return None;
				}
			} else {
				return None;
			}
		}
	}

	None
}

/// Scans the WAL segment file starting at `start_offset` for valid records.
/// Returns the number of intact records found after `start_offset`.
pub(crate) fn scan_valid_records_after(file_path: &Path, start_offset: u64) -> Result<usize> {
	let mut file = File::open(file_path)?;
	let file_size = file.metadata()?.len();
	if start_offset >= file_size {
		return Ok(0);
	}

	let compression = Wal::detect_compression_type(file_path).unwrap_or(CompressionType::None);

	file.seek(SeekFrom::Start(start_offset))?;
	let mut data = Vec::new();
	file.read_to_end(&mut data)?;

	let mut intact_count = 0;
	let mut pos = 0;

	while pos + HEADER_SIZE <= data.len() {
		let abs_pos = start_offset + pos as u64;
		let offset_in_block = (abs_pos % BLOCK_SIZE as u64) as usize;

		// Header cannot cross a block boundary
		if offset_in_block + HEADER_SIZE > BLOCK_SIZE {
			let bytes_to_next_block = BLOCK_SIZE - offset_in_block;
			pos += bytes_to_next_block;
			continue;
		}

		if let Some(next_pos) = try_validate_record(&data, start_offset, pos, compression) {
			intact_count += 1;
			pos = next_pos;
		} else {
			pos += 1;
		}
	}

	Ok(intact_count)
}

pub(crate) fn classify_wal_damage(
	file_path: &Path,
	last_valid_offset: usize,
	is_last_segment: bool,
) -> Result<WalDamage> {
	let metadata = fs::metadata(file_path)?;
	let file_size = metadata.len();

	let intact_records_after = scan_valid_records_after(file_path, last_valid_offset as u64)?;

	if is_last_segment && intact_records_after == 0 {
		Ok(WalDamage::TornTail {
			last_valid_offset,
			file_size,
		})
	} else {
		Ok(WalDamage::InteriorCorruption {
			last_valid_offset,
			intact_records_after,
			is_last_segment,
			file_size,
		})
	}
}

pub(crate) fn quarantine_wal_segment(wal_dir: &Path, segment_id: usize) -> Result<PathBuf> {
	let segment_path = wal_dir.join(format!("{segment_id:020}.wal"));
	if !segment_path.exists() {
		return Err(Error::Other(format!("WAL segment {segment_id:020}.wal does not exist")));
	}

	// Retention: keep the last 3 quarantine files per segment ID:
	// <id>.wal.corrupt, <id>.wal.corrupt.1, <id>.wal.corrupt.2
	let corrupt_base = wal_dir.join(format!("{segment_id:020}.wal.corrupt"));
	let corrupt_1 = wal_dir.join(format!("{segment_id:020}.wal.corrupt.1"));
	let corrupt_2 = wal_dir.join(format!("{segment_id:020}.wal.corrupt.2"));

	if corrupt_2.exists() {
		let _ = fs::remove_file(&corrupt_2);
	}
	if corrupt_1.exists() {
		let _ = fs::rename(&corrupt_1, &corrupt_2);
	}
	if corrupt_base.exists() {
		let _ = fs::rename(&corrupt_base, &corrupt_1);
	}

	fs::copy(&segment_path, &corrupt_base)?;
	fsync_directory(wal_dir)?;

	Ok(corrupt_base)
}

pub(crate) fn repair_corrupted_wal_segment(
	wal_dir: &Path,
	segment_id: usize,
	last_valid_offset: usize,
) -> Result<(PathBuf, u64)> {
	let segment_path = wal_dir.join(format!("{segment_id:020}.wal"));
	if !segment_path.exists() {
		return Err(Error::Other(format!("WAL segment {segment_id:020}.wal does not exist")));
	}
	// This truncates plaintext at an offset of plaintext: it never runs on a sealed segment, which
	// a key that does not fit makes look like a damaged one.
	if segment_looks_sealed(&segment_path)? {
		return Err(crate::error::EncryptionError::NotConfigured.into());
	}

	// 1. Quarantine original segment before modifying it
	let quarantine_path = quarantine_wal_segment(wal_dir, segment_id)?;

	// 2. Open file for in-place truncation on the same inode
	let file = OpenOptions::new().write(true).open(&segment_path)?;
	let old_len = file.metadata()?.len();
	file.set_len(last_valid_offset as u64)?;
	file.sync_all()?;
	fsync_directory(wal_dir)?;

	// 3. Clean up stale repair directory if present
	let repair_dir = wal_dir.join("repair_temp");
	if repair_dir.exists() {
		let _ = fs::remove_dir_all(&repair_dir);
	}

	let bytes_trimmed = old_len.saturating_sub(last_valid_offset as u64);
	Ok((quarantine_path, bytes_trimmed))
}

#[cfg(all(test, not(target_arch = "wasm32")))]
mod tests {
	use std::fs;
	use std::io::{Seek, Write};

	use tempfile::TempDir;
	use test_log::test;

	use super::*;
	use crate::wal::manager::Wal;
	use crate::wal::Options;
	use crate::{LSMIterator, WalRecoveryMode};

	       
	                                               
                                               
                                         
                                

                         
                                       

                                                            

                                                             
                                                                      

                                                             
                                   
                                                                              
                                                                              
                                                                              
                                             
                                   

                                                                  
                                   
                                                                              
                                                                              
                                                             
                                                                              
                                             
                                   

                                               
                                
                                                  

                                                 
                                               

                                                 
                       

                                                 
                                                
                                                                                 

                                                                               
            
             
                   
             
                                                                                
    

                                               
                                                                               

                                                            
                          
                                     
                                  
                       
                     
                         
    
   
             
                  
                                                                                      
    
  

	       
	                                      
                                         
                                
                                                
                                                                                 

                                                                              
                                                                                   
  

	       
	                                           
                                         
                                
                                       

                                                                  
                                                                   
                                   
                                                                              

                                   
                                                                              

                                   
                                                                              

                                                                       
                                
                                                  

                                                 
                                           

                                                 
                                           

                                                 
                       

                                                
                                                                                 

                                                             
             
                   
             
                                                                          
    

                                               
                                                                               

                                                                    
                          
                                     
                                  
                       
                     
                         
    
   
             
                  
                                                                   
    
  

	       
	                                       
                                         
                                
                                       

                                                      
                                                                            
                                                                   
                                                                              
                                                                              
                                             
                                   

                                                                   
                                                                              
                                                                              
                                             
                                   

                                               
                                
                                                  

                                                 
                                               

                                                 
                       

               
                                                
                                                                                 

                                                        
             
                   
             
                                                                                
    

                                               
                                                                               

                                                                 
                          
                                     
                                  
                       
                     
                         
    
   

                                                                                              
  

	       
	                                                    
                                         
                                
                                       

                                        
                                                             
                                                                     
  

	       
	                                  
                                         
                                
                                       

                             
                                
                                                  

                        
                                   
                                                               
                                                               

                                                 
                       

                                                                  
                                                              
                
                                                                                   

                                                           
                                                  

                                                              
                        
                                       
                                         
                                                               

                                                                          
                                                           
                                                     
                                         
             

                                                                         
                                                                                      
           
     
                 
                                                
        
                                         
                                                
          
     
   
            

                                       
                                                                                
                                                                                             

                                                                            
                                                                                            
  

	       
	                                                   
                                         
                                
                                       

                                          
                                
                                                  

                                                         
                                   
                                                               
                                                               

                                   
                                                               
                                                               

                                   
                                                               
                                                               

                       
                                          
                                          
                                          

                       
                                 
                                 
                                 
                       

                                                                   
                                                              
                
                                                                                   

                                                              
                                                  

                                                               
                                                                           
                                                                           
                                                                   

                                                                  
                                                                   
                        
                     
                            
                                                               

                                          
                                                           
                                                     
                                         
             

                                                                                      
           
     
                 
                                                
             
                                         
                                                
          
     
   
            

                                       
                                                                                  
                                                                              
          
             
               
             
                                                                       
    

                                                                          
                                        
                           
                                  
                       
                     
                         
    

                                                                                        
          
                                              
   
  

	       
	                                                  
                          

                                         
                                
                                       

                              
                                
                                                  

                                   
                                                               
                                                 

                                   
                                                               
                                                 

                       

                                         
                                                              
                                                                                  
                                                    

                                                       
                                                
                                                  

                                         
                
                             
               
      
          
                                                                       
    
                                               
   
  

	       
	                                        
                                                                          
                                             
                                         
                                
                                       

                                
                                                  

                                  
                                                            
                                                
                       

                                                
                                                  

                          
  

	       
	                                  
                          

                                         
                                
                                       

                        
                                
                                                  

                                  
                                                            
                                                
                       

                                                   
                                                
                                                                             

                                     
                                                                                  
                                            
  

	       
	                                              
                          

                                         
                                
                                       

                                             
                                                                 

                                        
                                   
                                                               
                                                               

                                
                                                  
                                                 

                                                           
                        

                                         
                                   
                                                               
                                                               

                                                 

                                                       
                       

                                                                
                                                
                                                                                 

                                       
             
                   
             
                                                                      
    

                                               
                                                                               

                                                          
                          
                                     
                                  
                       
                     
                         
    
   

             
                  
                                                                      
    
  

	       
	                                         
                          

                                         
                                
                                       

                                      
                                
                                                  

                          
                                   
                                                               
                                                 
                        

                                 
                                   
                                                               
                                          
                                 
                        

                                                                                
       
                                   
                                                               
                                                 
                       

                      
                                                               
                                                                                             

                                            
                                                  
                                                            
                     
                            
                                                               

                                          
                                                 
                                              
                                 
             

                     
                                                
                                                  

                                          
                
                             
               
      
          
                                                                            
    
                                                            
   

                                                            
                                                           
                                                                                  
                                                         
  

	       
	                                                         
                                         
                                
                                       

                                    
                                
                                                  

              
                                   
                                                               
                                                 
                        

              
                                   
                                                               
                                                 
                        

              
                                   
                                                               
                                                 
                       

                                       
                               
                                                                         

                                                                      
                                                                               

                                                
                                                                    
                                                                     
                                                                    

                                          
   
                                        
                              
                     
                       
               
                              
           
     
    
                        
   
   
                                        
                              
                     
                       
               
                              
           
     
    
                        
   
   
                                        
                              
                     
                       
               
                              
           
     
    
                        
   
  

	                                                                                
	                                                                                  
	                                                                        
	                                                                           
	                                                                               
	                                                                                  
	                                                
	       
	                                                                     
                                         
                                
                                       

                                
                                                  

                                      
                                   
                                                               
                                                 
                        

                                                                                 
                                                                                 
                                                    
                             
                                               
                                   
                                                              
                                                 
                       

                                                                                 

                                         
             
                   
     
                                                                                 
    

                                
          
                                                
                                     
                                       

                                
          
                                                
                                     
                              
  
}
