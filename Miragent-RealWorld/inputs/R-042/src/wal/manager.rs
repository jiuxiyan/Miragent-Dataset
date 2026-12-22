use std::fs::{self, File, OpenOptions};
use std::io::{self, Read, Seek, SeekFrom};
use std::path::{Path, PathBuf};
use std::sync::Arc;

use super::writer::Writer;
use super::{
	get_segment_range,
	list_segment_ids,
	sealed,
	segment_name,
	BufferedFileWriter,
	CompressionType,
	Error,
	IOError,
	Options,
	RecordType,
	Result,
	SyncGate,
	BLOCK_SIZE,
	HEADER_SIZE,
};
use crate::error::EncryptionError;
use crate::tde::EncryptionContext;

/// Write-Ahead Log (Wal) manager for coordinating WAL operations.
pub struct Wal {
	/// The currently active Writer for writing records. `None` only in a sealed WAL that was
	/// opened and has not made its first segment yet, see `open_with_min_log_number`.
	active_writer: Option<Writer>,

	/// Cloned file descriptor for the active WAL file, used to perform
	/// fsync outside the write lock so concurrent appends are not blocked.
	/// The fsync goes through the segment's `SyncGate`, see `sync_handle`.
	sync_fd: Option<Arc<File>>,

	/// The log number of the currently active Writer.
	active_log_number: u64,

	/// The directory where the WAL files are located.
	dir: PathBuf,

	/// Configuration options for the WAL instance.
	opts: Options,

	/// A flag indicating whether the WAL instance is closed or not.
	closed: bool,
}

impl Wal {
	/// Opens or creates a new WAL instance.
	#[allow(dead_code)]
	pub(crate) fn open(dir: &Path, opts: Options) -> Result<Self> {
		// Ensure the options are valid
		opts.validate()?;

		// Ensure the directory exists with proper permissions
		Self::prepare_directory(dir, &opts)?;

		// Clean up any stale .wal.repair files from previous crashed repair attempts
		Self::cleanup_stale_repair_files(dir)?;

		if let Some(context) = opts.context.encryption() {
			return Self::open_sealed(dir, 0, opts.clone(), context);
		}

		// Determine the active log number
		let active_log_number = Self::calculate_active_log_number(dir)?;

		// Create the active Writer and sync fd
		let (active_writer, sync_fd) = Self::create_writer(dir, active_log_number, &opts)?;

		Ok(Self {
			active_writer: Some(active_writer),
			sync_fd: Some(sync_fd),
			active_log_number,
			dir: dir.to_path_buf(),
			opts,
			closed: false,
		})
	}

	/// Opens or creates a WAL instance starting at a specific log number.
	///
	/// This is used when the manifest indicates a specific log_number should be
	/// used, avoiding the creation of intermediate empty WAL files.
	///
	/// # Arguments
	///
	/// * `dir` - WAL directory path
	/// * `min_log_number` - Minimum log number (actual may be higher if existing segments exist)
	/// * `opts` - WAL options
	///
	/// # Behavior
	///
	/// Uses `max(min_log_number, highest_on_disk)` as the actual starting log
	/// number. This ensures we never write to a log number lower than existing
	/// segments on disk.
	pub(crate) fn open_with_min_log_number(
		dir: &Path,
		min_log_number: u64,
		opts: Options,
	) -> Result<Self> {
		// Ensure the options are valid
		opts.validate()?;

		// Ensure the directory exists with proper permissions
		Self::prepare_directory(dir, &opts)?;

		// Clean up any stale .wal.repair files from previous crashed repair attempts
		Self::cleanup_stale_repair_files(dir)?;

		if let Some(context) = opts.context.encryption() {
			return Self::open_sealed(dir, min_log_number, opts.clone(), context);
		}

		// Use max of min_log_number and highest existing segment on disk.
		// This prevents writing to an old segment that could be skipped on recovery.
		//
		// Example scenario this fixes:
		// 1. Crash with segments #5, #6, #7 on disk
		// 2. Recovery replays all three into memtable
		// 3. Without this fix, new writes would go to segment #5
		// 4. If memtable flushes (log_number = 6), then crash again
		// 5. Segment #5 would be skipped, losing the new writes
		let highest_on_disk = Self::calculate_active_log_number(dir).unwrap_or(0);
		let active_log_number = std::cmp::max(min_log_number, highest_on_disk);

		if active_log_number > min_log_number {
			tracing::debug!(
				"WAL: advancing from min_log_number {} to {} (highest existing segment)",
				min_log_number,
				active_log_number
			);
		}

		// Create the active Writer and sync fd at the calculated log number
		let (active_writer, sync_fd) = Self::create_writer(dir, active_log_number, &opts)?;

		Ok(Self {
			active_writer: Some(active_writer),
			sync_fd: Some(sync_fd),
			active_log_number,
			dir: dir.to_path_buf(),
			opts,
			closed: false,
		})
	}

	/// Opens a sealed WAL: no segment is created and none is opened for appending.
	///
	/// A segment of a sealed WAL is never appended to after the process that wrote it is gone: a
	/// restart writes to a segment of its own, under a salt of its own, and this is the one thing
	/// that keeps a position of a segment's key from being sealed twice across runs. It is also
	/// made only once the segments of the WAL were replayed, because creating a file is not
	/// something that a key that does not fit may have caused: nothing in the directory changes
	/// until then. The number it will have is reserved here, past every segment on disk and not
	/// before `min_log_number`, and the file is created by the first rotation or the first
	/// append.
	fn open_sealed(
		dir: &Path,
		min_log_number: u64,
		opts: Options,
		context: &EncryptionContext,
	) -> Result<Self> {
		let active_log_number = match list_segment_ids(dir, Some("wal"))?.last() {
			Some(&highest) => std::cmp::max(min_log_number, highest.saturating_add(1)),
			None => min_log_number,
		};

		// The key of the segments that will be made. Asked for here, where waiting on a key
		// provider is allowed, and not when a segment is made.
		context.prepare(&[context.key_manager().active_key_id()])?;

		Ok(Self {
			active_writer: None,
			sync_fd: None,
			active_log_number,
			dir: dir.to_path_buf(),
			opts,
			closed: false,
		})
	}

	/// Creates a new Writer and sync fd for the given log number.
	/// If the segment file already exists, appends to it instead of
	/// overwriting.
	///
	/// Returns the Writer and an `Arc<File>` cloned from the same underlying
	/// file. The sync fd can be used to perform fsync outside the WAL write
	/// lock, allowing concurrent appends to proceed during the slow fsync.
	fn create_writer(dir: &Path, log_number: u64, opts: &Options) -> Result<(Writer, Arc<File>)> {
		if let Some(context) = opts.context.encryption() {
			return Self::create_sealed_writer(dir, log_number, opts, context);
		}

		let extension = opts.file_extension.as_deref().unwrap_or("wal");
		let file_name = segment_name(log_number, extension);
		let file_path = dir.join(&file_name);

		// Open or create the file (append mode ensures writes go to end)
		let file = Self::open_wal_file(&file_path, opts)?;

		// Clone the fd before BufWriter consumes ownership. This cloned fd
		// points to the same inode, so sync_all() on it will fsync all dirty
		// pages for this file regardless of which fd wrote them.
		// On platforms without dup (like WASI), open the file path again.
		let sync_fd = Arc::new(match file.try_clone() {
			Ok(cloned) => cloned,
			Err(_) => Self::open_wal_file(&file_path, opts)?,
		});

		// Get file size from the opened file handle
		let existing_size = file.metadata()?.len();

		if existing_size > 0 {
			// Existing file: detect the compression type from the file itself.
			// This prevents compression mismatch bugs when reopening with different
			// options.
			let detected_compression = Self::detect_compression_type(&file_path)?;

			// Calculate block_offset from file size
			let block_offset = (existing_size as usize) % BLOCK_SIZE;

			// Create buffered file writer
			let buffered_writer = BufferedFileWriter::new(file, BLOCK_SIZE);

			Ok((Writer::new(buffered_writer, false, detected_compression, block_offset), sync_fd))
		} else {
			// New file - use compression type from options
			let compression_type = opts.compression_type;

			// Create buffered file writer
			let buffered_writer = BufferedFileWriter::new(file, BLOCK_SIZE);

			let mut writer = Writer::new(buffered_writer, false, compression_type, 0);
			if compression_type != CompressionType::None {
				writer.add_compression_type_record()?;
			}
			Ok((writer, sync_fd))
		}
	}

	/// Creates the segment `log_number` of a sealed WAL, with its header written and fsynced and
	/// the directory entry durable, and returns its writer.
	///
	/// The file is created exclusively: one that is already there is an error and is left alone,
	/// never appended to. The header, with a salt that is drawn now, is made before the file is, so
	/// a key that cannot be had leaves nothing behind, and every segment that is created, a retry
	/// of the same number included, has a key of its own. If anything fails once the file exists it
	/// is removed again: it is this call's, it holds nothing but the header this call wrote, and no
	/// position was sealed under its key, so a later attempt may take the same number.
	fn create_sealed_writer(
		dir: &Path,
		log_number: u64,
		opts: &Options,
		context: &EncryptionContext,
	) -> Result<(Writer, Arc<File>)> {
		let extension = opts.file_extension.as_deref().unwrap_or("wal");
		let file_path = dir.join(segment_name(log_number, extension));

		let (header, cipher) = sealed::new_header(context, log_number, opts.compression_type)?;
		let file = Self::create_new_wal_file(&file_path, opts)?;

		let started = Self::start_sealed_segment(
			dir,
			&file_path,
			file,
			&header,
			cipher,
			opts.compression_type,
			opts,
		);
		if started.is_err() {
			if let Err(e) = fs::remove_file(&file_path) {
				tracing::error!(
					"A WAL segment that could not be started was left behind as {file_path:?}: {e}"
				);
			}
		}
		started
	}

	/// The part of `create_sealed_writer` after the file was created. The file is closed again
	/// when this returns an error, which the caller then removes.
	fn start_sealed_segment(
		dir: &Path,
		file_path: &Path,
		file: File,
		header: &[u8; sealed::HEADER_PAYLOAD_LEN],
		cipher: crate::tde::FileCipher,
		compression_type: CompressionType,
		opts: &Options,
	) -> Result<(Writer, Arc<File>)> {
		// Clone the fd before BufWriter consumes ownership, see `create_writer`.
		let sync_fd = Arc::new(match file.try_clone() {
			Ok(cloned) => cloned,
			Err(_) => Self::open_wal_file(file_path, opts)?,
		});
		            
                                                

		#[cfg_attr(not(test), allow(unused_mut))]
		let mut dest = BufferedFileWriter::new(file, BLOCK_SIZE);
		            
               
                                                                     
                                                                       
          
   

		let writer = Writer::start_sealed(dest, header, cipher, compression_type)?;
		            
                                                     
                                     
                         
                                 
       
   
		crate::lsm::fsync_directory(dir)
			.map_err(|e| Error::IO(IOError::new(e.kind(), &e.to_string())))?;
		Ok((writer, sync_fd))
	}

	/// Creates the file of a segment, which must not exist yet.
	#[cfg_attr(not(unix), allow(unused_variables))]
	fn create_new_wal_file(file_path: &Path, opts: &Options) -> Result<File> {
		let mut open_options = OpenOptions::new();
		open_options.read(true).write(true).create_new(true).append(true);

		#[cfg(unix)]
		{
			use std::os::unix::fs::OpenOptionsExt;
			if let Some(file_mode) = opts.file_mode {
				open_options.mode(file_mode);
			}
		}

		Ok(open_options.open(file_path)?)
	}

	/// Detects the compression type used in an existing WAL file.
	///
	/// Reads the first record's header. If it's a SetCompressionType record,
	/// parses and returns that compression type. Otherwise returns None (no
	/// compression).
	pub(crate) fn detect_compression_type(file_path: &Path) -> Result<CompressionType> {
		let mut file = File::open(file_path)?;

		// Read just enough for the header
		let mut header = [0u8; HEADER_SIZE];
		match file.read_exact(&mut header) {
			Ok(_) => {}
			Err(e) if e.kind() == io::ErrorKind::UnexpectedEof => {
				// File too short, assume no compression
				return Ok(CompressionType::None);
			}
			Err(e) => return Err(Error::IO(IOError::new(e.kind(), &e.to_string()))),
		}

		// A sealed segment is not appended to by a WAL that is not sealed, and nothing is done
		// to it: the open fails, and the segment stays as it is. It is known by the type of its
		// first record or by the start of the encryption header that is the payload of that
		// record, which stays when the type byte rots.
		let mut payload_start = [0u8; 4];
		let sealed_by_magic = file.read_exact(&mut payload_start).is_ok()
			&& payload_start == crate::tde::HEADER_MAGIC;
		file.seek(SeekFrom::Start(HEADER_SIZE as u64))?;
		if header[6] == RecordType::SegmentHeader as u8 || sealed_by_magic {
			return Err(EncryptionError::NotConfigured.into());
		}

		// Parse the record type from header byte 6
		let record_type_byte = header[6];
		let record_type = RecordType::from_u8(record_type_byte)?;

		if record_type == RecordType::SetCompressionType {
			// Read the compression type byte (length is in bytes 4-5)
			let length = u16::from_be_bytes([header[4], header[5]]);
			if length >= 1 {
				let mut compression_byte = [0u8; 1];
				file.read_exact(&mut compression_byte)?;
				return CompressionType::from_u8(compression_byte[0]);
			}
		}

		// First record is not SetCompressionType, so file has no compression
		Ok(CompressionType::None)
	}

	#[cfg_attr(not(unix), allow(unused_variables))]
	fn open_wal_file(file_path: &Path, opts: &Options) -> Result<File> {
		let mut open_options = OpenOptions::new();
		open_options.read(true).write(true).create(true).append(true);

		#[cfg(unix)]
		{
			use std::os::unix::fs::OpenOptionsExt;
			if let Some(file_mode) = opts.file_mode {
				open_options.mode(file_mode);
			}
		}

		Ok(open_options.open(file_path)?)
	}

	#[cfg_attr(not(unix), allow(unused_variables))]
	fn prepare_directory(dir: &Path, opts: &Options) -> Result<()> {
		// Directory should already be created by Tree::new()
		// Set permissions on Unix only; Windows NTFS uses ACLs and
		// set_permissions on directories can fail with ERROR_ACCESS_DENIED.
		#[cfg(unix)]
		if let Ok(metadata) = fs::metadata(dir) {
			let mut permissions = metadata.permissions();
			use std::os::unix::fs::PermissionsExt;
			permissions.set_mode(opts.dir_mode.unwrap_or(0o750));
			fs::set_permissions(dir, permissions)?;
		}

		Ok(())
	}

	fn calculate_active_log_number(dir: &Path) -> Result<u64> {
		let (_, last) = get_segment_range(dir, Some("wal"))?;
		// Return the last segment to append to, or 0 if no segments exist
		Ok(last)
	}

	/// Cleans up stale .wal.repair files from crashed repair processes.
	fn cleanup_stale_repair_files(dir: &Path) -> Result<()> {
		// Check if the directory exists
		if !dir.exists() {
			return Ok(());
		}

		// Read all files in the WAL directory
		let entries = match fs::read_dir(dir) {
			Ok(entries) => entries,
			Err(e) if e.kind() == io::ErrorKind::NotFound => {
				return Ok(());
			}
			Err(e) => {
				return Err(Error::IO(IOError::new(
					io::ErrorKind::Other,
					&format!("Failed to read WAL directory: {}", e),
				)));
			}
		};

		let mut removed_count = 0;

		// Find and remove all .wal.repair files
		for entry in entries.flatten() {
			let path = entry.path();
			if let Some(filename) = path.file_name() {
				let filename_str = filename.to_string_lossy();

				if filename_str.ends_with(".wal.repair") {
					match fs::remove_file(&path) {
						Ok(()) => {
							removed_count += 1;
							tracing::warn!(
								"Removed stale repair file from previous crashed repair: {}",
								filename_str
							);
						}
						Err(e) => {
							tracing::error!(
								"Failed to remove stale repair file {}: {}",
								filename_str,
								e
							);
							// Don't fail the entire open operation for this
						}
					}
				}
			}
		}

		if removed_count > 0 {
			tracing::debug!("Cleaned up {} stale .wal.repair files", removed_count);
		}

		Ok(())
	}

	/// Appends a record to the WAL.
	///
	/// # Arguments
	///
	/// * `rec` - A reference to the byte slice containing the record to be appended.
	///
	/// # Returns
	///
	/// A result indicating success or failure.
	///
	/// # Errors
	///
	/// This function may return an error if the WAL is closed, the provided
	/// record is empty, or any I/O error occurs during the write.
	pub(crate) fn append(&mut self, rec: &[u8]) -> Result<u64> {
		if self.closed {
			return Err(Error::IO(IOError::new(io::ErrorKind::Other, "WAL is closed")));
		}

		if rec.is_empty() {
			return Err(Error::IO(IOError::new(io::ErrorKind::Other, "buf is empty")));
		}

		tracing::trace!("WAL append: log_number={}, bytes={}", self.active_log_number, rec.len());

		self.active_writer_for_append()?.add_record(rec)?;

		// Return 0 for now (offset tracking can be added if needed)
		Ok(0)
	}

	/// Appends several records, `buf[ends[i - 1]..ends[i]]` being record `i` (`ends[-1]` is 0),
	/// to the active segment, and returns the segment they were all written to.
	///
	/// Each record is framed exactly as `append` frames it, so the segment holds the same
	/// bytes as one `append` per record, but the group reaches the file in one write (one
	/// per 32 KiB of framed data at most). All or nothing: a failure cuts the segment back to
	/// where it was before the first record and poisons the writer, see `Writer::add_records`.
	/// Nothing is written, and the writer is not poisoned, if a record is empty or `ends` is
	/// not an increasing list of offsets into `buf`.
	///
	/// The WAL only rotates through `&mut self`, so the whole group lands in one segment, the
	/// one returned: the caller holds the lock this is called under and rotation needs.
	pub(crate) fn append_group(&mut self, buf: &[u8], ends: &[usize]) -> Result<u64> {
		if self.closed {
			return Err(Error::IO(IOError::new(io::ErrorKind::Other, "WAL is closed")));
		}

		let mut start = 0;
		for &end in ends {
			if end <= start || end > buf.len() {
				return Err(Error::IO(IOError::new(
					io::ErrorKind::Other,
					"empty or out of range record in a group append",
				)));
			}
			start = end;
		}

		tracing::trace!(
			"WAL group append: log_number={}, records={}, bytes={}",
			self.active_log_number,
			ends.len(),
			start
		);

		if !ends.is_empty() {
			self.active_writer_for_append()?.add_records(buf, ends)?;
		}
		Ok(self.active_log_number)
	}

	/// The writer of the active segment, which a sealed WAL that has none yet makes first: the
	/// first append creates the segment whose number was reserved when the WAL was opened.
	fn active_writer_for_append(&mut self) -> Result<&mut Writer> {
		if self.active_writer.is_none() {
			let (writer, sync_fd) =
				Self::create_writer(&self.dir, self.active_log_number, &self.opts)?;
			self.active_writer = Some(writer);
			self.sync_fd = Some(sync_fd);
		}
		self.active_writer.as_mut().ok_or(Error::SegmentNotFound)
	}

	pub(crate) fn sync(&mut self) -> Result<()> {
		if self.closed {
			return Ok(());
		}
		// A WAL that has no segment yet has nothing to sync.
		self.active_writer.as_mut().map_or(Ok(()), Writer::sync)
	}

	/// Flushes buffered WAL data to OS cache (not to disk).
	/// For durability, call sync() instead.
	pub(crate) fn flush(&mut self) -> Result<()> {
		if self.closed {
			return Ok(());
		}
		self.active_writer.as_mut().map_or(Ok(()), Writer::write_buffer)
	}

	/// Returns what the caller needs to fsync the active segment outside the WAL
	/// write lock, allowing concurrent appends to proceed during the slow fsync.
	/// This is safe because fsync operates on the inode — all dirty pages
	/// from any fd pointing to the same file are persisted.
	///
	/// The handle belongs to the segment it was taken for: if the WAL rotates before the
	/// fsync, it still syncs that segment, and a failure poisons only that segment's writer.
	pub(crate) fn sync_handle(&self) -> SyncHandle {
		SyncHandle {
			target: self
				.active_writer
				.as_ref()
				.zip(self.sync_fd.as_ref())
				.map(|(writer, file)| (Arc::clone(file), writer.sync_gate())),
		}
	}

	                                                                           
	                               
	            
	                                                        
                                                     
                              
   
  

	                                                              
	            
	                                           
                                                            
  

	                                                                                        
	            
	                                           
                                                               
  

	                                                                                        
	                       
	            
	                                                         
                                                     
                                        
   
  

	                                                                                          
	                                                        
	            
	                                                                                           
                                                     
                                             
   
  

	                                                                                  
	            
	                                                                                             
                                                
  

	                                                                                       
	            
	                                                
                                                          
  

	                                                                                             
	         
	            
	                                                          
                                                                    
  

	                                                                                            
	                                          
	            
	                                                     
                                                     
                                
   
  

	                                                                       
	            
	                                        
                                                     
                          
   
  

	                                                                                   
	            
	                                                                          
                                                 
  

	                                                                                           
	                                 
	            
	                                          
                              
  

	                                                                                       
	            
	                                          
                                                              
  

	/// Whether an append or an fsync of the active segment failed, so that its writer refuses
	/// every append until a rotation replaces it.
	pub(crate) fn needs_replacement(&self) -> bool {
		self.active_writer.as_ref().is_some_and(Writer::is_poisoned)
	}

	/// Whether the active writer is held, see `rotate_with`.
	pub(crate) fn is_held(&self) -> bool {
		self.hold_below().is_some()
	}

	/// The segment number below which everything must be in tables for the hold of the active
	/// writer to end, if it is held.
	pub(crate) fn hold_below(&self) -> Option<u64> {
		self.active_writer.as_ref().and_then(Writer::held)
	}

	/// Ends the hold of the active writer if it is the one for `below`, the bound the caller read
	/// with `hold_below` while it checked that the segments below it are in tables. A hold that
	/// was set again since is left alone.
	pub(crate) fn release_hold(&mut self, below: u64) {
		if let Some(writer) = self.active_writer.as_mut() {
			if writer.held() == Some(below) {
				writer.release_hold();
			}
		}
	}

	pub(crate) fn close(&mut self) -> Result<()> {
		if self.closed {
			return Ok(());
		}

		let log_number = self.active_log_number;
		tracing::debug!("Closing WAL #{:020}", log_number);

		self.closed = true;

		// Sync and close the active writer (already fsyncs file data)
		let Some(writer) = self.active_writer.as_mut() else {
			// A sealed WAL that never made a segment has written nothing.
			return Ok(());
		};
		writer.close()?;

		// Fsync the directory to persist metadata changes
		crate::lsm::fsync_directory(&self.dir)
			.map_err(|e| Error::IO(IOError::new(e.kind(), &e.to_string())))?;

		tracing::debug!("WAL #{:020} closed and synced successfully", log_number);

		Ok(())
	}

	pub(crate) fn get_dir_path(&self) -> &Path {
		&self.dir
	}

	/// Returns the active log number
	pub(crate) fn get_active_log_number(&self) -> u64 {
		self.active_log_number
	}

	/// Explicitly rotates the active WAL to a new file.
	///
	/// The active log number and writer only change once the new segment exists
	/// and its directory entry is durable, so a failed rotation leaves the WAL
	/// exactly as it was. The memtable tags and the segment a record is logged in
	/// are both read from the active log number, and they must never run ahead of
	/// the writer.
	///
	/// The old segment is synced first. If that fails, the rotation fails and the
	/// segment's writer is poisoned. A segment whose fsync already failed is not synced
	/// again, because the retry could report success for pages the kernel dropped, and the
	/// rotation goes ahead: it is how a poisoned writer is replaced. What the segment holds
	/// past its last good fsync was never acknowledged as durable, and the failure was
	/// reported to whoever ran into it. Its tail may be damaged after a crash. In the default
	/// recovery mode that is repaired by cutting the segment back to its valid prefix before
	/// the segments after it are replayed.
	///
	/// Records of unknown durability in that segment must not be left behind records that are
	/// acknowledged after them, so the new writer is held: it refuses every append and sync
	/// until the caller releases it, once the memtables tagged with the failed segment are in
	/// tables. Whether the sync was skipped, and so whether the writer is held, is read once, under
	/// the lock the caller holds, together with the decision to skip the sync, so every rotation
	/// gets it, whoever makes it. A writer that is held already is empty and is not synced; its
	/// successor inherits the hold, with its bound.
	///
	/// `before_sync` runs just before that fsync, under the caller's WAL lock, so no record
	/// can be appended after it and before the fsync. It is where the caller makes durable what
	/// the records point to: none may reach the disk ahead of it. It does not run for a segment
	/// whose fsync already failed, which is not fsynced again, nor for one that is held, and an
	/// error from it fails the rotation with the WAL as it was.
	pub(crate) fn rotate_with(&mut self, before_sync: impl FnOnce() -> Result<()>) -> Result<u64> {
		let old_log_number = self.active_log_number;

		let Some(active) = self.active_writer.as_mut() else {
			// A sealed WAL that has no segment yet: there is nothing to sync and no record for
			// `before_sync` to make safe, and the number that is reserved is the one that is
			// made, so that the numbers of the segments have no gap.
			let (writer, sync_fd) = Self::create_writer(&self.dir, old_log_number, &self.opts)?;
			self.active_writer = Some(writer);
			self.sync_fd = Some(sync_fd);
			return Ok(old_log_number);
		};
		let new_log_number = old_log_number + 1;

		let held = active.held();
		let sync_failed = active.sync_failed();
		let uncut = active.left_uncut();
		if !sync_failed && held.is_none() {
			before_sync()?;
			active.sync()?;
		}

		tracing::debug!("WAL rotating: {:020} -> {:020}", old_log_number, new_log_number);

		// Create a new Writer and sync fd for the new log number
		let (mut new_writer, new_sync_fd) =
			Self::create_writer(&self.dir, new_log_number, &self.opts)?;

		// Fsync the directory to ensure new file is visible after crash. A sealed segment did it
		// before it was handed over: it must not fail after the file is there, or the number
		// would be taken by a file that nothing refers to.
		if !self.opts.context.is_sealed() {
			crate::lsm::fsync_directory(&self.dir)
				.map_err(|e| Error::IO(IOError::new(e.kind(), &e.to_string())))?;
		}

		// A sealed segment that could not be cut back after a failed append may end in damage. A
		// recovery that finds damage in a segment that later ones follow does not repair it, so
		// what replaces it takes no commit until its memtables are in tables, as after a failed
		// fsync, and the segment is below the log number by the time the first one is logged.
		if sync_failed || held.is_some() || uncut {
			new_writer.hold(held.unwrap_or(new_log_number));
		}
		self.active_writer = Some(new_writer);
		self.sync_fd = Some(new_sync_fd);
		self.active_log_number = new_log_number;

		tracing::debug!(
			"WAL rotated and fsynced: {:020} -> {:020}",
			old_log_number,
			new_log_number
		);

		Ok(new_log_number)
	}

	                                                                                       
	            
	                                                
                             
  
}

impl Drop for Wal {
	/// Attempt to fsync data on drop, in case we're running without sync.
	fn drop(&mut self) {
		if !self.closed {
			self.close().ok();
		}
	}
}

/// What `WalManager::sync` fsyncs through outside the WAL lock: a clone of the active
/// segment's file and the segment's `SyncGate`.
pub(crate) struct SyncHandle {
	/// The file and its gate, `None` for a sealed WAL that has no segment yet, which has nothing
	/// to sync.
	target: Option<(Arc<File>, Arc<SyncGate>)>,
}

impl SyncHandle {
	/// fsyncs the segment. Fails if an earlier fsync of it failed.
	pub(crate) fn sync(&self) -> Result<()> {
		match &self.target {
			Some((file, gate)) => gate.sync(file),
			None => Ok(()),
		}
	}

	                                                                            
	            
	                                               
                                         
                          
   
  

	                                                                                       
	                                                                                        
	            
	                                        
                                                             
  
}

/// Thread-safe WAL handle that encapsulates lock management.
///
/// Provides `sync()` and `flush()` methods that manage the internal
/// RwLock, matching VLog's pattern. The expensive fsync in `sync()`
/// is performed outside the write lock using a pre-cloned file
/// descriptor, allowing concurrent WAL appends to proceed.
pub(crate) struct WalManager {
	pub(crate) inner: Arc<parking_lot::RwLock<Wal>>,
	                                               
             
                                        
}

impl WalManager {
	pub(crate) fn new(wal: Wal) -> Self {
		Self {
			inner: Arc::new(parking_lot::RwLock::new(wal)),
			            
                                                  
		}
	}

	                                               
	            
	                                      
                                                       
  

	/// Syncs WAL data to disk using two-phase pattern:
	/// 1. Under write lock: flush BufWriter to OS page cache
	/// 2. Outside lock: fsync to disk via pre-cloned fd, through the segment's `SyncGate`
	///
	/// Appends, and a rotation, may run between the two phases. The fsync belongs to the segment
	/// of the first phase: if it fails, that segment's writer is poisoned, so an append that
	/// landed in the meantime is never acknowledged by a later fsync (the gate makes it wait for
	/// this one and then fail), and a rotation that got there first has already synced the
	/// segment and leaves the new one alone.
	pub(crate) fn sync(&self) -> Result<()> {
		let handle = {
			let mut wal = self.inner.write();
			// A held segment has nothing to sync, and a sync that finds nothing pending must
			// not read as success for the segment it replaced.
			if wal.is_held() {
				return Err(super::segment_held());
			}
			wal.flush()?;
			wal.sync_handle()
		};
		handle.sync()?;
		            
                                                                
		Ok(())
	}

	/// Flushes WAL buffer to OS page cache (no fsync).
	pub(crate) fn flush(&self) -> Result<()> {
		let mut wal = self.inner.write();
		wal.flush()?;
		Ok(())
	}

	/// Returns a write guard for direct WAL access (append, rotate, close).
	pub(crate) fn write(&self) -> parking_lot::RwLockWriteGuard<'_, Wal> {
		self.inner.write()
	}

	/// Returns a read guard for read-only WAL access.
	pub(crate) fn read(&self) -> parking_lot::RwLockReadGuard<'_, Wal> {
		self.inner.read()
	}
}

#[cfg(all(test, not(target_arch = "wasm32")))]
mod tests {
	use tempdir::TempDir;
	use test_log::test;

	use super::*;

	fn create_temp_directory() -> TempDir {
		TempDir::new("test").unwrap()
	}

	       
	                                
                                         
                                
                                                                             

                                      
                          
                      

                              
                                    
                     

              
                     
                     

                             
                                              
                     

                 
                               
  

	       
	                        
                                         
                                
                                                                             

                
                                                    

                           
                                                         
                                                             

                      
                                                               

                                     

                                
                                                                     
                                                                     
  

	       
	                                      
              

                                         
                                

                                                                        
                                                                                         
                                                                                         

                                                           
                                                                    
                                                                    

                                                                      
                                                   
                                                                     

                                                
          
                                                             
                                           
    
          
                                                             
                                           
    

                                                                          
              
          
                                                     
                                   
    
  

	       
	                                  
                                         

                                    
   
                                 
                                                           
                                      
                        
   

                                    
                                                                     
                        
                                                                                 

                                                
   
                                 
                                                           
                                      
                        
   

                                                  
                                                   
            
                          
                                                                    
              
                                                                    

                         
                                                                                 
                                                                                         
  

	       
	                                            
                    

                                 

                                         

                                                                  
                                        
                                  
                                   
                                   
                                       
                                                            
                                 
                                         
                              
                                                 
                                         
    

                                                                           
                                                                 
                                                      
                                 
                                                           
                               
                        

                                 
             
                                                                                  
                                                                   
   

                                                                        
                                                   
            
                          
                                                                    
              
                                                                                 

                                                
            
                                                                                           
                                     

                                                        
                              
           
                   
                                                                              
     
     
                                   
              
         
             
                                                                       
      
               
                  
     
   

                           
                             
          
                   
                                                               
                     
    
  

	                                                                         
	                                                                    
	             
	   
	                                                                   
	                                                                           
	                                                                        
	                                                            
	       
	                                                   
                    

                                 

                                         

                                              
   
                                                   
                                                           
                                                 
                                                 
                        
   

                                                                       
                                                                        
                                             
   
                                                                        
                                                           
                                                                           
                                                       
                        
   

                                                                                
            
                                                                                           
                                     

                                                      
                                                                    
                                              

                                                                     
                                              

                                                                               
                                                                    
             
                                         
                                                                                       
    
  

	                                                                     
	                                    
	       
	                                                  
                    

                                 

                                         

                                           
   
                                                                        
                                                           
                                               
                                               
                        
   

                                                           
                                                                       
   
                                                              
                                                           
                                                                            
                                                     
                        
   

                                                                 
            
                                                                                           
                                     

                                                                    
                                            

                                                                     
                                            

                                                                    
             
                                       
                                                  
    
  

	                                                                    
	                                                                        
	           
	   
	                                                                      
	                                                                         
	       
	                                                   
                    

                                 

                                         

                                                      
   
                                                                        
                                                           
                                     
                        
   

                                                                          
                                                                  
                                                                  
                                     

                                                                
             
                                 
                         
                                                               
    

                                                                 
                                    
                                                                   
                                                                       

                                                                        
             
                                 
                        
                                                                             
    
  

	                                                               
	                                                     
	       
	                                                 
                    

                                 

                                         

                                                     
   
                                                   
                                                           
                                     
                        
   

                                  
                                                                  
                                                                  
                                     

                               
                                                                   
                                                                       

                                                                 
             
                                 
                         
                                                                                 
    
  

	                                                                   
	                      
	   
	                                              
	                                                                             
	                                                              
	                                                                                      
	                                                                 
	       
	                                                         
                                         
                                 

                                                          
                                                
   
                                 
                                                                           
                                              
                                             
                        
   

                     
   
                                 
                                                                           
                                                                     
                                              
                                             
                        
   

                     
   
                                 
                                                                           
                                              
                                             
                        
   

                                            
                                                      
            
                          
                    
            
                 
                              
                                          
                                         
     
              

                                                           
                                                           
                                                           

                                                                             
                                                                           
                 
   
                                 
                                                                           

                                            
                                                                                        

                                                                           
              
              
                                                                                
     

                        
   

                                                                                 
                                       
   
                                 
                                                                           

              
                                
      
                                                                                         
     

                        
   
  

	/// `sizes` as records of that many bytes each: one buffer and where each one ends.
	fn group(sizes: &[usize]) -> (Vec<u8>, Vec<usize>) {
		let mut buf = Vec::new();
		let mut ends = Vec::new();
		for (i, size) in sizes.iter().enumerate() {
			buf.extend(std::iter::repeat_n(i as u8 + 1, *size));
			ends.push(buf.len());
		}
		(buf, ends)
	}

	fn segment_len(dir: &Path, log_number: u64) -> u64 {
		fs::metadata(dir.join(format!("{log_number:020}.wal"))).unwrap().len()
	}

	                                                                                       
	                                                                                     
	       
	                        
                                         
                                                                        
                                          

                                               
                                                            
                                                                       

                                                                                    
                                      
                                                                            
                    
                    
                                                 
                
   
                                                   
                                                                                    
             
                                                                       
                                                                   
    

                        
                                                                
                       
  

	                                                                                   
	                                                                  
	       
	                                                                
                                         
                                                                        
                                  
                                            

                                         
                                                                                  
                                                                             
                                                                                    
                                                                                    
                                                                               
                                                                          
                                                               

                                             
                                                      
                                                   

                                                                               
                                          

                       
                                                                                 
  

	                                                                                            
	                
	       
	                                                      
                                         
                                                                        
                                  

                                                             
                                     
                                                                               
                                   
                                    
                              
         
     
                                  
                                                
                                             
                       
  

	                                                                                              
	                                                                         
	       
	                                                               
                                         
                                                                        
                                  
                       
                                            
                                                   

                                                    
                                     
                                                                       
               
                                                                                  
                                             
                                                               
                                             
                                                                      
                                                    
                                                                               
                                                   

                                  
                                                     
                                
                       
  

	                                                                                          
	                                                 
	       
	                                                             
                                         
                                                                        
                                  
                          
                               
                             

                                                     
                                
                                    
                         
         
     
                                  
                                                                          
                              
                                                                                
                      
                       
  
}
