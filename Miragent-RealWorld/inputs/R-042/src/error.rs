use std::cmp::Reverse;
use std::sync::atomic::{AtomicBool, AtomicU64, Ordering};
use std::sync::{Arc, OnceLock};
use std::time::Instant;
use std::{fmt, io};

use parking_lot::RwLock;

/// Result returning Error
pub type Result<T> = std::result::Result<T, Error>;

/// `Error` is a custom error type for the storage module.
/// It includes various variants to represent different types of errors that can
/// occur.
#[derive(Clone, Debug)]
#[non_exhaustive]
pub enum Error {
	Abort,              // The operation was aborted
	Io(Arc<io::Error>), // An I/O error occurred
	Send(String),
	Receive(String),
	CorruptedBlock(String),
	Compression(String),
	KeyNotInOrder,
	FilterBlockEmpty,
	Decompression(String),
	InvalidFilename(String),
	CorruptedTableMetadata(String),
	InvalidTableFormat,
	/// A table or database is stored in a legacy layout that this code does not read in place.
	/// Opening the database with `Tree::new` migrates it; this is returned by paths that cannot
	/// (a checkpoint restore, a direct table open).
	LegacyFormat(String),
	/// Migrating a database written by an older version or another engine failed. The database
	/// was left as it was or as a restartable half-migrated state; opening it again resumes.
	MigrationFailed(String),
	TableMetadataNotFound,
	Wal(String),
	BlockNotFound,
	/// The batch of a commit encodes to more bytes than one WAL record can hold, `u32::MAX`.
	/// Nothing of it reaches the WAL.
	BatchTooLarge,
	InvalidBatchRecord,
	TransactionWriteConflict,
	TransactionRetry,
	TransactionClosed,
	EmptyKey,
	TransactionWriteOnly,
	TransactionReadOnly,
	TransactionWithoutSavepoint,
	KeyNotFound,
	WriteStall {
		reason: WriteStallReason,
	},
	ArenaFull, // Memtable arena is full, need rotation
	FileDescriptorNotFound,
	TableIDCollision(u64),
	TableNotFound(u64),
	PipelineStall,
	/// A commit group failed after part of it was applied, and the database stopped. Whether the
	/// commits of that group took effect is decided by recovery when the database is opened
	/// again, so a commit of that group that fails with this error has an unknown outcome. A
	/// commit that was refused because the database had stopped did not start. Reads of data that
	/// was already visible keep working, including after a compaction that ran while the group was
	/// applied: a compaction keeps every version above the visible sequence number, and the newest
	/// one at or below it.
	DatabaseStopped(String),
	Other(String), // Other errors
	NoSnapshot,
	CommitFail(String),
	LoadManifestFail(String),
	Corruption(String), // Data corruption detected
	ManifestCorruption(String), /* Manifest inconsistency detected (e.g., log_number exceeds
	                     * WAL segments) */
	/// No manifest exists but the directory holds database files, so opening
	/// would start a new database over them and discard them.
	ManifestMissing(String),
	/// The manifest was being replaced when a step failed from the rename on, so the file on disk
	/// is either the old manifest or the new one, and the new one may not be durable.
	ManifestWriteUncertain(String),
	/// A restore from a checkpoint began to replace the files of the database and did not finish,
	/// so they are neither the database as it was nor the checkpoint.
	RestoreInterrupted(String),
	InvalidArgument(String),
	InvalidTag(String),
	InterleavedIteration, // Interleaved iteration not supported
	/// WAL corruption detected during recovery, includes location for repair
	WalCorruption {
		segment_id: usize,
		offset: usize,
		message: String,
	},
	SSTable(crate::sstable::error::SSTableError), // SSTable-specific errors
	/// Encryption at rest failed: a key problem, an authentication failure or an unreadable
	/// encryption header. None of these is ever repaired by dropping data.
	Encryption(EncryptionError),
}

// Implementation of Display trait for Error
impl fmt::Display for Error {
	fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
		match self {
            Self::Abort => write!(f, "Operation aborted"),
            Self::Io(err) => write!(f, "IO error: {err}"),
            Self::Send(err) => write!(f, "Send error: {err}"),
            Self::Receive(err) => write!(f, "Receive error: {err}"),
            Self::CorruptedBlock(err) => write!(f, "Corrupted block: {err}"),
            Self::Compression(err) => write!(f, "Compression error: {err}"),
            Self::KeyNotInOrder => write!(f, "Keys are not in order"),
            Self::FilterBlockEmpty => write!(f, "Filter block is empty"),
            Self::Decompression(err) => write!(f, "Decompression error: {err}"),
            Self::InvalidFilename(err) => write!(f, "Invalid filename: {err}"),
            Self::CorruptedTableMetadata(err) => write!(f, "Corrupted table metadata: {err}"),
            Self::InvalidTableFormat => write!(f, "Invalid table format"),
            Self::LegacyFormat(err) => write!(f, "Legacy format: {err}"),
            Self::MigrationFailed(err) => write!(f, "Migration failed: {err}"),
            Self::TableMetadataNotFound => write!(f, "Table metadata not found"),
            Self::Wal(err) => write!(f, "WAL error: {err}"),
            Self::BlockNotFound => write!(f, "Block not found"),
            Self::BatchTooLarge => write!(f, "Batch too large: a batch encodes to at most {} bytes", u32::MAX),
            Self::InvalidBatchRecord => write!(f, "Invalid batch record"),
            Self::TransactionWriteConflict => write!(f, "Transaction write conflict"),
            Self::TransactionRetry => write!(f, "Transaction retry required: snapshot is older than the commit oracle's GC window"),
            Self::TransactionClosed => write!(f, "Transaction closed"),
            Self::EmptyKey => write!(f, "Empty key"),
            Self::TransactionWriteOnly => write!(f, "Transaction is write-only"),
            Self::TransactionReadOnly => write!(f, "Transaction is read-only"),
            Self::TransactionWithoutSavepoint => write!(f, "Transaction has no savepoint to rollback to"),
            Self::KeyNotFound => write!(f, "Key not found"),
            Self::WriteStall { reason } => write!(f, "Write stall: {:?}", reason),
            Self::ArenaFull => write!(f, "Memtable arena is full"),
            Self::FileDescriptorNotFound => write!(f, "File descriptor not found"),
			Self::TableIDCollision(id) => write!(f, "CRITICAL ERROR: Table ID collision detected. New table ID {id} conflicts with a table ID in the merge list."),
			Self::TableNotFound(id) => write!(f, "Table not found: {id}"),
			Self::PipelineStall => write!(f, "Pipeline stall"),
			Self::DatabaseStopped(err) => write!(f, "Database stopped: {err}"),
            Self::Other(err) => write!(f, "Other error: {err}"),
            Self::NoSnapshot => write!(f, "No snapshot available"),
            Self::CommitFail(err) => write!(f, "Commit failed: {err}"),
            Self::LoadManifestFail(err) => write!(f, "Failed to load manifest: {err}"),
            Self::Corruption(err) => write!(f, "Data corruption detected: {err}"),
            Self::ManifestCorruption(err) => write!(f, "Manifest corruption detected: {err}"),
            Self::ManifestMissing(err) => write!(f, "Manifest missing: {err}"),
            Self::ManifestWriteUncertain(err) => write!(f, "Manifest write outcome unknown: {err}"),
            Self::RestoreInterrupted(err) => write!(f, "Restore interrupted: {err}"),
            Self::InvalidArgument(err) => write!(f, "Invalid argument: {err}"),
            Self::InvalidTag(err) => write!(f, "Invalid tag: {err}"),
            Self::InterleavedIteration => write!(f, "Interleaved iteration not supported: cannot mix next() and next_back() on same iterator"),
            Self::WalCorruption { segment_id, offset, message } => write!(
                f,
                "WAL corruption in segment {} at offset {}: {}",
                segment_id, offset, message
            ),
            Self::SSTable(err) => write!(f, "SSTable error: {err}"),
            Self::Encryption(err) => write!(f, "Encryption error: {err}"),
        }
	}
}

// Implementation of Error trait for Error
impl std::error::Error for Error {}

impl Error {
	/// Creates a WalCorruption error with the given segment ID, offset, and
	/// message
	pub fn wal_corruption(segment_id: usize, offset: usize, message: impl Into<String>) -> Self {
		Self::WalCorruption {
			segment_id,
			offset,
			message: message.into(),
		}
	}
}

// Implementation to convert io::Error into Error
impl From<io::Error> for Error {
	fn from(e: io::Error) -> Error {
		Error::Io(Arc::new(e))
	}
}

impl From<crate::wal::Error> for Error {
	fn from(err: crate::wal::Error) -> Self {
		match err {
			// Keeps its type: whoever handles it must tell a key from damage.
			crate::wal::Error::Encryption(err) => Error::Encryption(err),
			err => Error::Wal(err.to_string()),
		}
	}
}

impl From<crate::sstable::error::SSTableError> for Error {
	fn from(err: crate::sstable::error::SSTableError) -> Self {
		Error::SSTable(err)
	}
}

impl From<EncryptionError> for Error {
	fn from(err: EncryptionError) -> Self {
		Error::Encryption(err)
	}
}

impl<T> From<std::sync::PoisonError<T>> for Error {
	fn from(_err: std::sync::PoisonError<T>) -> Self {
		Error::Other("Lock poisoned - another thread panicked while holding the lock".to_string())
	}
}

/// Why a key provider could not hand out key material.
///
/// Carries no free text on purpose: a provider's own message can name key ids or account
/// identifiers, and this type ends up in logs through `Debug`.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
#[non_exhaustive]
pub enum KeyProviderFailure {
	/// The provider could not be reached or is throttling. Trying again later may succeed.
	Unavailable,
	/// The provider answered and refused, or failed. Trying again will not help.
	Failed,
	/// The operating system's random number generator failed, so no fresh per-file key
	/// material could be drawn.
	RandomSource,
}

/// Why encrypted data could not be written or read.
///
/// The texts name no key id, no key material and no path, so they are safe to log. Every one of
/// these is a statement about keys, headers or authentication, never about the shape of the data
/// that follows, so none of them may be answered by repairing or deleting a file.
#[derive(Debug, Clone, PartialEq, Eq)]
#[non_exhaustive]
pub enum EncryptionError {
	/// A file is encrypted but no key manager is configured.
	NotConfigured,
	/// A plaintext file was found in a database that is encrypted.
	PlaintextInEncryptedDb,
	/// The key manager has never held the key id the file names.
	UnknownKeyId,
	/// The key the file names has been retired, so its data can no longer be read, or a new file
	/// was about to be written under a key that is not active.
	KeyRetired,
	/// The file header is intact but does not authenticate under the configured key, so the key
	/// is not the one the file was written with.
	WrongKey,
	/// Sealed bytes failed authentication: they were corrupted, changed, or moved to another
	/// file, position or kind.
	AuthenticationFailed,
	/// The file uses a cipher suite this build does not support, or one that is reserved.
	UnsupportedSuite,
	/// The file uses an encryption format version, or a feature of the format, that this build
	/// does not support. A header whose checksum matched but that uses what this version leaves
	/// unused is reported as this and not as damage.
	UnsupportedVersion,
	/// The encryption header is truncated, fails its checksum or is otherwise not well formed.
	/// A checksum failure is media corruption, which is told apart from a wrong key on purpose.
	MalformedHeader,
	/// The key provider could not supply what was asked of it.
	KeyProvider(KeyProviderFailure),
	/// The file belongs to a different database than the one that is open.
	DbIdMismatch,
	/// The file is not the file the caller expected: its header names another file kind or id.
	/// This is what a file that was renamed or copied over another looks like.
	FileIdMismatch,
	/// A seal was asked for at a position that is not strictly after the last one sealed under
	/// the same file key. Sealing there would repeat a nonce.
	PositionReuse,
	/// The caller passed arguments that cannot be sealed or opened, such as a block kind that
	/// does not belong to the file kind. A programming error, never produced by file contents
	/// alone.
	InvalidInput(&'static str),
	/// Encryption is configured, but the database, or the checkpoint that is being restored into
	/// it, is not encrypted. Encryption is chosen when a database is created and is never added
	/// to one that exists, so this is refused and nothing is changed. A plaintext file inside a
	/// database that is encrypted is `PlaintextInEncryptedDb`.
	NotEncrypted,
	/// A checkpoint is encrypted with another cipher suite than the database it is restored into.
	/// A database keeps the suite that was chosen when it was created.
	SuiteMismatch,
}

impl EncryptionError {
	/// Whether trying the same operation again later may succeed. Only a provider that is
	/// temporarily unavailable qualifies; everything else is a fact about the files or the keys.
	pub const fn is_retryable(&self) -> bool {
		matches!(self, Self::KeyProvider(KeyProviderFailure::Unavailable))
	}

	/// The class the background tasks sort this error into, see
	/// [`BackgroundErrorHandler::classify_error`]. The match is exhaustive on purpose: an error
	/// added later has to be given a class here before the crate builds, and has none by default.
	pub(crate) const fn class(&self) -> EncryptionClass {
		match self {
			Self::KeyProvider(KeyProviderFailure::Unavailable) => EncryptionClass::Retryable,
			Self::WrongKey
			| Self::UnknownKeyId
			| Self::KeyRetired
			| Self::NotConfigured
			| Self::NotEncrypted
			| Self::PlaintextInEncryptedDb
			| Self::DbIdMismatch
			| Self::SuiteMismatch
			| Self::FileIdMismatch
			| Self::UnsupportedSuite
			| Self::UnsupportedVersion
			| Self::MalformedHeader
			| Self::KeyProvider(KeyProviderFailure::Failed) => EncryptionClass::Key,
			Self::AuthenticationFailed | Self::PositionReuse => EncryptionClass::Integrity,
			Self::KeyProvider(KeyProviderFailure::RandomSource) | Self::InvalidInput(_) => {
				EncryptionClass::Fatal
			}
		}
	}
}

/// What a failure of encryption at rest says about what to do next. See
/// [`BackgroundErrorHandler::classify_error`] for what each class does to a background task.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub(crate) enum EncryptionClass {
	/// The key provider could not be reached. Asking again later may work.
	Retryable,
	/// The configuration, the key or the files do not fit one another. Asking again changes
	/// nothing, and no file is to be repaired or removed because of it.
	Key,
	/// Sealed bytes failed to authenticate, or a seal was refused for reusing a position. Not a
	/// fact about the key, and not damage that a repair could tell from tampering.
	Integrity,
	/// The environment cannot provide what sealing needs, or the code asked for what cannot be
	/// sealed.
	Fatal,
}

impl fmt::Display for KeyProviderFailure {
	fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
		match self {
			Self::Unavailable => write!(f, "the key provider is unavailable"),
			Self::Failed => write!(f, "the key provider failed"),
			Self::RandomSource => write!(f, "the system random number generator failed"),
		}
	}
}

impl fmt::Display for EncryptionError {
	fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
		match self {
			Self::NotConfigured => {
				write!(f, "the data is encrypted but no key manager is configured")
			}
			Self::PlaintextInEncryptedDb => {
				write!(f, "a plaintext file was found in an encrypted database")
			}
			Self::UnknownKeyId => {
				write!(f, "the key manager does not know the key the data was encrypted with")
			}
			Self::KeyRetired => write!(f, "the key is retired and cannot be used"),
			Self::WrongKey => {
				write!(f, "wrong key: the encryption header does not authenticate under it")
			}
			Self::AuthenticationFailed => {
				write!(f, "authentication failed: the data is corrupt, was changed, or was moved")
			}
			Self::UnsupportedSuite => write!(f, "unsupported cipher suite"),
			Self::UnsupportedVersion => write!(f, "unsupported encryption format version"),
			Self::MalformedHeader => write!(f, "malformed encryption header"),
			Self::KeyProvider(failure) => write!(f, "key provider error: {failure}"),
			Self::DbIdMismatch => write!(f, "the file belongs to a different database"),
			Self::FileIdMismatch => write!(f, "the file is not the one that was expected"),
			Self::PositionReuse => {
				write!(f, "refusing to seal at a position that would repeat a nonce")
			}
			Self::InvalidInput(reason) => write!(f, "invalid encryption input: {reason}"),
			Self::NotEncrypted => write!(
				f,
				"the data is not encrypted but encryption is configured, and encryption cannot be \
				 added to a database that exists"
			),
			Self::SuiteMismatch => {
				write!(f, "the data uses another cipher suite than the database")
			}
		}
	}
}

impl std::error::Error for EncryptionError {}

/// Error severity levels
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
#[non_exhaustive]
pub enum ErrorSeverity {
	/// Error can be ignored
	NoError = 0,
	/// Error is recoverable, background work continues
	SoftError = 1,
	/// Error requires stopping writes, may auto-recover
	HardError = 2,
	/// Error is fatal, database must stop
	FatalError = 3,
	/// Unrecoverable error (e.g., data corruption)
	Unrecoverable = 4,
}

/// Reason for background error (for classification)
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
#[non_exhaustive]
pub enum BackgroundErrorReason {
	MemtablaFlush,
	Compaction,
	ManifestWrite,
	/// A commit group failed after part of it was applied to a memtable or an L0 table.
	CommitGroup,
}

/// Reason for write stall - used for logging and metrics.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
#[non_exhaustive]
pub enum WriteStallReason {
	/// Too many immutable memtables queued for flush
	MemtableLimit,
	/// Too many L0 files awaiting compaction
	L0FileLimit,
}

/// Represents a background error with its severity and context
#[derive(Debug, Clone)]
#[non_exhaustive]
pub struct BackgroundError {
	pub error: Error,
	pub severity: ErrorSeverity,
	pub reason: BackgroundErrorReason,
	/// When the error was recorded, on a monotonic clock.
	pub timestamp: Instant,
}

/// Handler for background errors that propagates errors to user operations
pub struct BackgroundErrorHandler {
	/// The current error of each reason, at most one per reason
	bg_errors: RwLock<Vec<BackgroundError>>,
	/// Fast atomic flag for write path checks
	is_db_stopped: AtomicBool,
	/// The error of the commit group that stopped the database, kept apart from `bg_errors` so
	/// that a flush, a compaction or a checkpoint can refuse to run without taking the lock, and
	/// so that no recovery can end it.
	commit_group_stop: OnceLock<Error>,
	/// Stats tracking
	error_count: AtomicU64,
}

impl BackgroundErrorHandler {
	/// Creates a new background error handler
	pub fn new() -> Self {
		Self {
			bg_errors: RwLock::new(Vec::new()),
			is_db_stopped: AtomicBool::new(false),
			commit_group_stop: OnceLock::new(),
			error_count: AtomicU64::new(0),
		}
	}

	/// Classify error severity based on error type and context.
	///
	/// A failure of encryption at rest (`Error::Encryption`) is sorted by what it says, and the
	/// class decides what a background task does with it:
	///
	/// | class | errors | severity | tried again | what follows |
	/// |---|---|---|---|---|
	/// | retryable | `KeyProvider(Unavailable)` | soft | yes, after the capped backoff | nothing stops; the work waits for the provider |
	/// | key | `WrongKey`, `UnknownKeyId`, `KeyRetired`, `NotConfigured`, `NotEncrypted`, `PlaintextInEncryptedDb`, `DbIdMismatch`, `SuiteMismatch`, `FileIdMismatch`, `UnsupportedSuite`, `UnsupportedVersion`, `MalformedHeader`, `KeyProvider(Failed)` | hard | no | writes stop, with this error |
	/// | integrity | `AuthenticationFailed`, `PositionReuse` | unrecoverable | no | writes stop until the database is opened again, reported as this class |
	/// | fatal | `KeyProvider(RandomSource)`, `InvalidInput` | fatal | no | writes stop for good |
	///
	/// No class repairs, moves or removes a file: that is not something a task does when it fails,
	/// and a key that does not fit says nothing about the files. The error keeps its type all the
	/// way here, and its text names no key, key id or path.
	///
	/// A soft error is recorded and does not stop writes, so a provider that is away for a while
	/// costs the database nothing but the flushes and compactions that wait for it, and the stall
	/// that follows if they wait long enough. A hard one stops writes, and the first flush that
	/// succeeds afterwards ends it, as it ends any hard error.
	pub(crate) fn classify_error(error: &Error, reason: BackgroundErrorReason) -> ErrorSeverity {
		match (reason, error) {
			// A memtable or a table holds batches that were never published: the process
			// cannot go on
			(BackgroundErrorReason::CommitGroup, _) => ErrorSeverity::Unrecoverable,

			(_, Error::Encryption(err)) => match err.class() {
				EncryptionClass::Retryable => ErrorSeverity::SoftError,
				EncryptionClass::Key => ErrorSeverity::HardError,
				EncryptionClass::Integrity => ErrorSeverity::Unrecoverable,
				EncryptionClass::Fatal => ErrorSeverity::FatalError,
			},

			// Corruption errors are unrecoverable
			(
				_,
				Error::Corruption(_)
				| Error::CorruptedBlock(_)
				| Error::ManifestCorruption(_)
				| Error::SSTable(_),
			) => ErrorSeverity::Unrecoverable,

			// Table ID collision is a critical consistency error
			(_, Error::TableIDCollision(_)) => ErrorSeverity::Unrecoverable,

			// Corrupted table metadata is unrecoverable
			(_, Error::CorruptedTableMetadata(_)) => ErrorSeverity::Unrecoverable,

			// The manifest on disk may not be the one in memory: nothing may be retried on it
			(_, Error::ManifestWriteUncertain(_)) => ErrorSeverity::FatalError,

			// I/O errors during memtable flush are fatal
			(BackgroundErrorReason::MemtablaFlush, Error::Io(_)) => ErrorSeverity::FatalError,

			// Retryable compaction errors are soft errors: background work continues and
			// retries, writes continue until L0 stall threshold is reached
			(BackgroundErrorReason::Compaction, _) => ErrorSeverity::SoftError,

			// Manifest write I/O is fatal
			(BackgroundErrorReason::ManifestWrite, Error::Io(_)) => ErrorSeverity::FatalError,

			// Default: treat as hard error for safety
			_ => ErrorSeverity::HardError,
		}
	}

	/// Whether a background task that failed with `error` tries the work again, `severity` being
	/// what `set_error` answered for it.
	///
	/// A memtable flush is tried again after any error below `FatalError`, as it always was, with
	/// one exception: an encryption error that trying again cannot cure (a key that does not fit, a
	/// failed authentication) is not, because every attempt would create the table again, write the
	/// large values to the value log again and fail at the same place. A compaction is tried again
	/// after any error that is soft, and after an encryption error only if it is of the retryable
	/// class: every other error stops the database.
	pub(crate) fn retries(
		error: &Error,
		severity: ErrorSeverity,
		reason: BackgroundErrorReason,
	) -> bool {
		match (reason, error) {
			(BackgroundErrorReason::MemtablaFlush, Error::Encryption(err)) => {
				err.is_retryable() && severity < ErrorSeverity::FatalError
			}
			(BackgroundErrorReason::MemtablaFlush, _) => severity < ErrorSeverity::FatalError,
			(BackgroundErrorReason::Compaction, Error::Encryption(err)) => {
				err.is_retryable() && severity < ErrorSeverity::HardError
			}
			(BackgroundErrorReason::Compaction, _) => severity == ErrorSeverity::SoftError,
			_ => false,
		}
	}

	/// The most severe error, the earliest of those equally severe.
	fn most_severe(errors: &[BackgroundError]) -> Option<&BackgroundError> {
		errors.iter().min_by_key(|e| (Reverse(e.severity), e.timestamp))
	}

	/// Sets the stopped flag from `errors`, which the caller holds the lock of.
	fn update_stopped(&self, errors: &[BackgroundError]) {
		let stopped = errors.iter().any(|e| e.severity >= ErrorSeverity::HardError);
		self.is_db_stopped.store(stopped, Ordering::Release);
	}

	/// Set a background error. This is called by background tasks when they encounter errors.
	/// Returns the severity of the error now recorded for `reason`: the new error's, or that of
	/// the more severe one it did not replace.
	pub fn set_error(&self, error: Error, reason: BackgroundErrorReason) -> ErrorSeverity {
		let severity = Self::classify_error(&error, reason);
		let bg_error = BackgroundError {
			error: error.clone(),
			severity,
			reason,
			timestamp: Instant::now(),
		};

		// An error of a reason replaces the one it has only if it is more severe, and one reason
		// never hides another's: each is ended by its own recovery
		let mut errors = self.bg_errors.write();
		match errors.iter_mut().find(|e| e.reason == reason) {
			Some(existing) if severity <= existing.severity => {
				tracing::debug!(
					"Background error not updated: new severity {:?} <= existing {:?}, error: {:?}, reason: {:?}",
					severity,
					existing.severity,
					error.to_string(),
					reason
				);
				return existing.severity;
			}
			Some(existing) => *existing = bg_error.clone(),
			None => errors.push(bg_error.clone()),
		}
		self.update_stopped(&errors);
		drop(errors);

		// Update stats
		self.error_count.fetch_add(1, Ordering::Relaxed);

		if severity >= ErrorSeverity::HardError {
			tracing::error!(
				"Background error (severity {:?}, reason {:?}, timestamp {:?}): {}",
				severity,
				bg_error.reason,
				bg_error.timestamp,
				error
			);
		} else {
			tracing::warn!(
				"Background error (severity {:?}, reason {:?}, timestamp {:?}): {}",
				severity,
				bg_error.reason,
				bg_error.timestamp,
				error
			);
		}
		severity
	}

	/// Ends the error recorded for `reason` once the work that failed has succeeded, so that
	/// writes are accepted again. Only an error that may auto-recover (below `FatalError`) is
	/// ended: a fatal one stays, and so does the error of any other reason, however it compares.
	/// Returns whether an error was ended.
	pub(crate) fn recover(&self, reason: BackgroundErrorReason) -> bool {
		self.recover_below(reason, ErrorSeverity::FatalError)
	}

	/// Like [`recover`](Self::recover), but ends only a soft error: one that stopped nothing, such
	/// as a key provider that was away. A compaction that fails for any other reason leaves its
	/// error on record for good, and a later compaction that works does not end it.
	pub(crate) fn recover_soft(&self, reason: BackgroundErrorReason) -> bool {
		self.recover_below(reason, ErrorSeverity::HardError)
	}

	/// Ends the error recorded for `reason` if its severity is below `limit`.
	fn recover_below(&self, reason: BackgroundErrorReason, limit: ErrorSeverity) -> bool {
		let mut errors = self.bg_errors.write();
		let Some(at) = errors.iter().position(|e| e.reason == reason && e.severity < limit) else {
			return false;
		};
		let recovered = errors.remove(at);
		self.update_stopped(&errors);
		drop(errors);
		tracing::info!(
			"Background error recovered (severity {:?}, reason {:?}): {}",
			recovered.severity,
			recovered.reason,
			recovered.error
		);
		true
	}

	/// Check if the database is stopped due to a background error.
	/// Returns the error if stopped, Ok(()) otherwise.
	/// This is the fast path check used before user operations.
	pub fn check_error(&self) -> Result<()> {
		// Fast path: check atomic flag first
		if !self.is_db_stopped.load(Ordering::Acquire) {
			return Ok(());
		}

		// Slow path: get the actual error
		let errors = self.bg_errors.read();
		if let Some(error) = Self::most_severe(&errors) {
			if error.severity >= ErrorSeverity::HardError {
				return Err(error.error.clone());
			}
		}

		Ok(())
	}

	/// Records that a commit group failed after part of it was applied: every commit fails with
	/// `error` from now on, and `commit_group_error` returns it.
	pub(crate) fn stop_commit_group(&self, error: Error) {
		let _ = self.commit_group_stop.set(error.clone());
		self.set_error(error, BackgroundErrorReason::CommitGroup);
	}

	/// The error that stopped the database because a commit group failed after part of it was
	/// applied, if one did.
	///
	/// A memtable or a table then holds batches of the group that were never published. Nothing
	/// may move them to a table, compact tables that hold them, or checkpoint them: the WAL keeps
	/// the group for recovery, and a table that held only some of it would split it.
	///
	/// A compaction that overlapped the group before it failed keeps those batches, and the
	/// version of each of their keys that readers can see. That is one extra version per key of
	/// the group in flight, kept until a later compaction rewrites the key after the group was
	/// published; at the bottom level a cold key can keep it indefinitely. A stopped database
	/// admits no further compaction, so nothing is added after the stop, and a reopen publishes
	/// whatever recovery finds.
	pub(crate) fn commit_group_error(&self) -> Option<Error> {
		self.commit_group_stop.get().cloned()
	}

	/// Get the current background error, if any
	pub fn get_error(&self) -> Option<BackgroundError> {
		Self::most_severe(&self.bg_errors.read()).cloned()
	}

	/// Check if database is stopped (fast path, lock-free)
	pub fn is_db_stopped(&self) -> bool {
		self.is_db_stopped.load(Ordering::Acquire)
	}

	/// Get the error count
	pub fn error_count(&self) -> u64 {
		self.error_count.load(Ordering::Relaxed)
	}

	                                                       
	            
	                           
                                          
                 
               
                                                     
                                              
  
}

impl Default for BackgroundErrorHandler {
	fn default() -> Self {
		Self::new()
	}
}

            
           
                    

              

        
                                    
                                                             
                                                               
                                                                
                                                                    
  

        
                                
                                              
                                    

                     
                    
                                                            
                                        
    

                                   
                                          
                                       
  

        
                                   
                                              

                           
                    
                                                            
                                        
    

                                   

                                       
                    
                                                             
                                        
    

                                   
                                           
                                           
                                                        
  

        
                                      
                                              

                           
                    
                                                            
                                        
    

                                                       

                                                   
                    
                                                            
                                     
    

                                         
                                                   
                                                                       
  

        
                                                             
                                              

                
                                                                                         
                                                 
                                   

                                                                 
                                    
                                         
                                                                                            
  

        
                                         
                                              

                                   
                                                   
                                        
    
                                                  

                                                                  
                                   
                                          
  

        
                                                                     
                                              
                                                                               
                                                                                           
                                                                                        

                                                                 
                                   
                                                                                        
                                                                  
                                          
  

        
                                                                 
                                              
                                                                                        
                    
                                                      
                                     
    

                                                                 
                                   
                                               
                                                                  
                                                            
  

        
                                                                  
                                              
                                   
                                                                
                                     
    
                                                 
                                                                            
                                    
                                         

                                   
                                         
                                                            
                                                     

                                 
                                                              
                                         
  

                                                                                              
                                                                                    
        
                                                          
                                    
                                               
                                                         
                   
           
                                                                                    
                                       
           
                                       
           
                                                                                    
    

                                                                                   
                                                                                    
                                                                                  
                                                     
           
                                                                    
                   
     
                                                                    
                                                                                       
   
  

                                                                                                
                                                                      
        
                                                                   
                                              
                                                                    
                                   
                                                       
                                        
    
                                                  

                                                                                       
                                                                           
                                                  
  

        
                        
                                              

                    
                                                            
                                        
    

                                   
                        
                                    
                                         
  

                                                                                         
                                             
        
                                                                          
                                              
                                
                                                   
                                        
    
                                               

            
                                                                                         
                                                                                            

                                             
                                                          
                                                                     
                                                                  
                                   
  

                                                                   
        
                                                          
                                              
                                                                                        
                                                                 
                                         

                                                                                         
                                   
                                                                                        
                                                           
  

                                                                                                 
        
                                                                      
                                            
                                                               
                                   
                                               
                  
                                                                    
                                                                  
           
                                                                  
                                                                    
    
                                              
                                                                                       
                                                                              
                                                                                           
   
  

                                                                                               
                                                 
        
                                                                                   
                      
                                                         
                                
                       
                                       
                                             
                           
                                      
                                                 
                                              
                                                 
        
                             
             
                                                               
        
             
                          
                                                       
                
          
        
             
                                
        
       
                                    
      
        
    
                          
                           
    
                
                                                                                
              
                            
            
                                                   
     
                                                                        
   
  

                                                                                            
                                                                 
                                                      
       
                                  
                                           
                                 
                               
                             
                                         
                                     
                                       
                                    
                                                                 
                                                            
                                                                  
                                 
                                   
                                  
                                                                                       
                                 
                                  
   
  

                                              
             
                                       
                                                
                                      
                                    
                                  
                                              
                                          
                                            
                                         
                                        
                                       
                                         
                                        
                                          
                                       
                                        
   
  

        
                                                               
                                                                                     
               
                                                 
  

        
                                                                              
                                       
                                             
                     
                                                        
                                                      
    
                                                                                        
                            
                                                       
                                                   
    
                                                                             
                                                                                   
   
  

        
                                                            
                                       
                               
                              
                                                                                    
                                   
                                                                             
                                                                               
                                                        
                                     
                                                                                   
   
  

        
                                                          
                                       
                                                                                       
                                                       
   
  

        
                                               
                                                                            
                                    
                          
  

                                                                               
                                 
                                                              
                           
                              
             
                                                                
              
                    
                  
                     
                    
                              
                    
                     
                      
                        
                          
                       
                                                       
                                                                            
                                                                                  
   
  

        
                                                             
                                       
                                                            
   
  

        
                                             
                                       
                                                                                        
   
  

        
                                                                             
                 
                                        
                                     
                                        
    
                                       
                                              
                                                           
                                                     
                                                               
                                                        
     
                          
                  
                                                                                     
                                                         
    
                                                                                          
              
                                           
                                     
                                       
      
                                 
             
     
   
  

        
                                                                                
                                                    
                                       
                                              
                                                                         
              
                                                              
                       
             
     
   
                                                                                     
                                           
                                                                                     
                                                                                       
                                                               
                                                                                    
                                                                                        
                                                                                              
                                                                                    
                                                                                      
  

        
                                                                        
                                                 
                                       
                                              
                                                                         
              
                                                              
                       
             
     
   
                                                                                            
         
              
                                                                                   
   
                                                                                      
                                                                          
                                                                                     
    
   
                                                                                        
                                                                                              
                                                                                     
                                                                                     
                                           
         
                            
                                       
     
                                           
         
                            
                                     
     
  

                                                                                             
                                                                                    
        
                                                                             
                                       
                                               
                                              
                                                                          
                               
                                   
                                                  
                                                       
                                                                               
     
                             
                                                 
                                                                              
             
                                                                                      
               
       
                                                                    
                                                                               
                                                  
     
                                                            
                                                 
                                                                                
             
                                                                                      
               
       
     
    
   
  

        
                                                                   
                                              
                                   
                                                            
                                     
    
                                                     
                                              
                                                                 
                                                                                              

                                                                  
                                                         
                                                 
                                     
    
                                                  
                                  
  

        
                                                                         
                                       
                                               
                                                                                        
                                                     
                                                                 
                                                                              
                                                                                
    
   
  
 
