use std::fmt::Debug;
use std::sync::atomic::{AtomicBool, AtomicU64, Ordering};
use std::sync::{Arc, Mutex};
use std::thread::JoinHandle;
use std::time::{Duration, Instant, SystemTime, UNIX_EPOCH};

use parking_lot::RwLock;

/// Defines the logical clock that SurrealKV will use to measure
/// commit timestamps and retention periods checks.
pub trait LogicalClock: Debug + Send + Sync {
	/// Returns the current logical timestamp.
	/// Guarantees monotonicity: each call returns a value > previous calls.
	fn now(&self) -> u64;
}

/// A high-performance logical clock that combines wall-clock time with monotonicity.
///
/// Uses a background thread to periodically sync with system time,
/// and fast monotonic `Instant::now()` for high-performance time queries
/// between syncs to avoid expensive syscalls on every commit.
pub struct DefaultLogicalClock {
	/// The inner strcuture of this clock
	inner: Arc<DefaultLogicalClockInner>,
}

impl Drop for DefaultLogicalClock {
	fn drop(&mut self) {
		self.shutdown();
	}
}

/// The inner structure of the timestamp oracle
pub struct DefaultLogicalClockInner {
	/// The latest monotonic counter for this oracle
	timestamp: AtomicU64,
	/// Reference time when this clock was last synced with system clock
	reference: RwLock<(u64, Instant)>,
	/// Specifies whether timestamp syncing is enabled in the background
	#[cfg_attr(target_family = "wasm", allow(dead_code))]
	resync_enabled: AtomicBool,
	/// Stores a handle to the current timestamp syncing background thread
	#[cfg_attr(target_family = "wasm", allow(dead_code))]
	resync_handle: Mutex<Option<JoinHandle<()>>>,
	/// Interval at which the clock resyncs with the system clock
	#[cfg_attr(target_family = "wasm", allow(dead_code))]
	resync_interval: Duration,
}

impl Default for DefaultLogicalClock {
	fn default() -> Self {
		Self::new()
	}
}

impl std::fmt::Debug for DefaultLogicalClock {
	fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
		f.debug_struct("DefaultLogicalClock")
			.field("current_timestamp", &self.current_timestamp())
			.field("current_unix_ns", &Self::current_unix_ns())
			.field("current_time_ns", &self.current_time_ns())
			.finish()
	}
}

impl DefaultLogicalClock {
	pub fn new() -> Self {
		// Get the current unix time in nanoseconds
		let reference_unix = Self::current_unix_ns();
		// Get a new monotonically increasing clock
		let reference_time = Instant::now();
		// Return the current timestamp clock
		let clock = Self {
			inner: Arc::new(DefaultLogicalClockInner {
				timestamp: AtomicU64::new(reference_unix),
				reference: RwLock::new((reference_unix, reference_time)),
				resync_enabled: AtomicBool::new(true),
				resync_handle: Mutex::new(None),
				resync_interval: Duration::from_secs(1),
			}),
		};
		// Start up the resyncing thread
		clock.spawn_clock_sync();
		// Return the clock
		clock
	}

	/// Returns the current timestamp for this oracle
	#[inline]
	pub fn current_timestamp(&self) -> u64 {
		self.inner.timestamp.load(Ordering::Acquire)
	}

	/// Gets the current system time in nanoseconds since the Unix epoch
	#[inline]
	pub(crate) fn current_unix_ns() -> u64 {
		// Get the current system time
		let timestamp = SystemTime::now().duration_since(UNIX_EPOCH);
		// Count the nanoseconds since the Unix epoch
		timestamp.unwrap_or_default().as_nanos() as u64
	}

	/// Gets the current estimated time in nanoseconds since the Unix epoch
	#[inline]
	pub(crate) fn current_time_ns(&self) -> u64 {
		// Get the current reference time
		let reference = *self.inner.reference.read();
		// Calculate the nanoseconds since the Unix epoch
		reference.0 + reference.1.elapsed().as_nanos() as u64
	}

	/// Shutdown the oracle resync, waiting for background threads to exit
	fn shutdown(&self) {
		#[cfg(not(target_family = "wasm"))]
		{
			// Disable timestamp resyncing
			self.inner.resync_enabled.store(false, Ordering::Release);
			// Take the thread handle and unpark the thread
			if let Some(handle) = self.inner.resync_handle.lock().unwrap().take() {
				handle.thread().unpark();
				handle.join().unwrap();
			}
		}
	}

	/// Start the resyncing thread after creating the oracle
	#[cfg(not(target_family = "wasm"))]
	fn spawn_clock_sync(&self) {
		// Clone the underlying clock inner
		let inner = Arc::clone(&self.inner);
		// Store the resync interval for the thread
		let interval = inner.resync_interval;
		// Spawn a new thread to handle timestamp resyncing
		let handle = std::thread::spawn(move || {
			// Check whether the timestamp resync process is enabled
			while inner.resync_enabled.load(Ordering::Acquire) {
				// Wait for a specified time interval
				std::thread::park_timeout(interval);
				// Get the current unix time in nanoseconds
				let reference_unix = Self::current_unix_ns();
				// Get a new monotonically increasing clock
				let reference_time = Instant::now();
				// Store the timestamp and monotonic instant
				*inner.reference.write() = (reference_unix, reference_time);
			}
		});
		// Store and track the thread handle
		*self.inner.resync_handle.lock().unwrap() = Some(handle);
	}

	#[cfg(target_family = "wasm")]
	fn spawn_clock_sync(&self) {
		// Background threads not supported on WASM
	}
}

impl LogicalClock for DefaultLogicalClock {
	#[inline]
	fn now(&self) -> u64 {
		// Store the number of spins
		let mut spins = 0;
		// Loop until we reach the next incremental timestamp
		loop {
			// Get current time estimate
			let mut version = self.current_time_ns();
			// Ensure monotonicity via compare-and-swap loop
			let current = self.inner.timestamp.load(Ordering::Acquire);
			// Ensure version is greater than last timestamp
			if version <= current {
				version = current + 1;
			}
			// Try to update the timestamp
			if self
				.inner
				.timestamp
				.compare_exchange_weak(current, version, Ordering::AcqRel, Ordering::Acquire)
				.is_ok()
			{
				return version;
			}
			// Ensure the thread backs off when under contention
			if spins < 10 {
				std::hint::spin_loop();
			} else if spins < 100 {
				std::thread::yield_now();
			} else {
				std::thread::park_timeout(Duration::from_micros(10));
			}
			spins += 1;
		}
	}
}

            
           
              

        
                                             
                                                                           
             
                 
                              
    
                                            
                            
    
                                 

                                                           
                                    
           
                                        
                                                                                   
           
     
   
  

        
                                       
                                         

                                
                   
                                
                                                                                          
                        
   
  

        
                                     
                                         
                        

                                                

                        
                                                                             
  

        
                                                  
                                   

                                                   
                                                       
                           

                                                  
                  
                                  
                                            

                                            
                     
                          
                                              
     
      

                        
   

                         
                         
                          
   

                                                                              
                                              
                                    

                   
                                        
           
               
                                                                 
              
       
        
     
              
   
  

        
                                        
                                

                                                   
                                                  
                           

                                                              
                 
                                  
                                

                                            
                      
                          
                                               
                                                                   
     
      

                        
   

                         
                          
   
  

        
                                                   
                                         

                    
                        
                                                     

                                                 
                                  
                                                                                          

                                           
                     
               
   

                        
                                                     
                                  

                                                                                
          
                       
                                                            
        
    
  
 
