//! A lock-free, fixed-size, power-of-two circular ring buffer for the commit
//! pipeline.
//!
//! Ported from SurrealMX (`src/ring.rs`), with one addition:
//! [`CommitRing::publish_with`] hands a still-held previous occupant to the
//! caller, under the slot's write lock, before overwriting it.
//!
//! Every committing transaction claims the next sequence number with a
//! single `fetch_add` and publishes its entry into slot `seq & mask`. Three
//! contiguous watermarks are derived from the slots:
//!
//! - the published prefix: every sequence at or below it has been written;
//! - the completed prefix: every entry at or below it has either published its merge version or
//!   aborted (see [`RingEntry::is_complete`]);
//! - the retired prefix: no live transaction's conflict window reaches it.
//!
//! A slot is reused one lap later, by `seq + capacity`. The publisher of
//! the later sequence waits until the slot's previous occupant is both
//! published and complete before overwriting it. That wait is bounded by
//! the duration of one in-flight commit, never by a reader, and it is what
//! keeps the watermarks sound across laps: an overwritten slot always held
//! a published, complete entry, so neither prefix can wedge behind a slot
//! that was overwritten before the prefix reached it, and the completed
//! prefix can never pass an entry that is still in flight.
//!
//! A slot's sequence number is only written while holding the slot's write
//! lock, so a reader holding the read lock always sees the sequence number
//! that matches the entry. A reader that finds a later occupant knows the
//! entry it wanted is gone, and must treat it conservatively.
//!
//! Once the retired prefix passes an entry, its slot releases the entry but
//! keeps its sequence number, so retired commits stop pinning memory while
//! waiting a lap to be overwritten. The release is not part of retiring: a
//! large retired range is released a bounded number of slots at a time
//! ([`CommitRing::release_retired`]), and until then the entry is still
//! readable, though nothing reads it. The retired prefix never passes the
//! completed prefix, so a released entry was complete, and a slot that
//! holds its own sequence number without an entry reads as gone.

use std::sync::atomic::Ordering;
use std::sync::Arc;

use super::sync::{backoff, AtomicU64, CachePadded, RwLock};

/// Default capacity of the commit ring buffer (must be a power of two).
/// Test and Miri builds use a far smaller ring, so that ordinary tests lap it
/// and exercise the overflow path for long-lived conflict windows.
pub(crate) const DEFAULT_COMMIT_RING_CAPACITY: usize = if cfg!(any(test, miri)) {
	1024
} else {
	65536
};

/// The sequence number held by a slot that has never been published.
/// Sequence numbers handed out by a ring always start above it.
const SLOT_EMPTY: u64 = 0;

/// An entry stored in the commit ring.
pub(crate) trait RingEntry {
	/// Whether the owning transaction has finished with this entry, having
	/// either published its merge version or aborted. Must be monotonic:
	/// once it returns `true` it must never return `false` again.
	fn is_complete(&self) -> bool;
}

/// The outcome of reading a ring slot for a specific sequence number.
pub(crate) enum SlotRead<R> {
	/// The sequence has been claimed, but its entry is not published yet.
	Pending,
	/// The entry was published and complete, and has since been overwritten
	/// by a later lap or released after retirement, so its contents are no
	/// longer available.
	Gone,
	/// The entry published at this sequence.
	Ready(R),
}

/// A single pre-allocated slot in the commit ring.
struct Slot<T> {
	/// The sequence number of the current occupant, or [`SLOT_EMPTY`].
	/// Only written while holding the `entry` write lock, after the entry
	/// itself, so it is stable while the read lock is held and a lock-free
	/// load that observes a sequence number is always backed by a
	/// published entry.
	seq: AtomicU64,
	/// The current occupant's entry.
	entry: RwLock<Option<Arc<T>>>,
}

/// A fixed-size power-of-two lock-free ring buffer for OCC commits.
pub(crate) struct CommitRing<T> {
	/// The pre-allocated circular array of slots.
	slots: Box<[Slot<T>]>,
	/// Bitmask for fast circular indexing: `seq & mask`.
	mask: u64,
	/// The number of slots, and so the distance between two sequence
	/// numbers sharing a slot.
	capacity: u64,
	/// The first sequence number handed out by this ring.
	start: u64,
	/// The next sequence number to hand out to a committing transaction.
	next: CachePadded<AtomicU64>,
	/// The contiguous published prefix bound.
	published: CachePadded<AtomicU64>,
	/// The contiguous completed prefix bound.
	completed: CachePadded<AtomicU64>,
	/// The highest sequence number that has been retired: no live or future
	/// transaction's conflict window reaches at or below it.
	taken: CachePadded<AtomicU64>,
	/// The highest sequence number whose slot `release_retired` has visited,
	/// never above `taken`.
	released: CachePadded<AtomicU64>,
}

impl<T: RingEntry> CommitRing<T> {
	/// Creates a new commit ring buffer with a capacity rounded up to the next
	/// power of two, handing out sequence numbers from `start_seq` (at least
	/// one, since zero marks an empty slot).
	pub(crate) fn new(capacity: usize, start_seq: u64) -> Self {
		let capacity = capacity.max(1).next_power_of_two();
		let start = start_seq.max(SLOT_EMPTY + 1);
		let slots = (0..capacity)
			.map(|_| Slot {
				seq: AtomicU64::new(SLOT_EMPTY),
				entry: RwLock::new(None),
			})
			.collect();
		Self {
			slots,
			mask: capacity as u64 - 1,
			capacity: capacity as u64,
			start,
			next: CachePadded::new(AtomicU64::new(start)),
			published: CachePadded::new(AtomicU64::new(start - 1)),
			completed: CachePadded::new(AtomicU64::new(start - 1)),
			taken: CachePadded::new(AtomicU64::new(start - 1)),
			released: CachePadded::new(AtomicU64::new(start - 1)),
		}
	}

	/// Atomically claims the next sequential slot in O(1).
	#[inline(always)]
	pub(crate) fn claim(&self) -> u64 {
		self.next.fetch_add(1, Ordering::Relaxed)
	}

	/// Accesses the slot for the given sequence number in O(1).
	#[inline(always)]
	fn slot(&self, seq: u64) -> &Slot<T> {
		let idx = usize::try_from(seq & self.mask).unwrap_or(0);
		&self.slots[idx]
	}

	                                                      
	   
	                                                                       
	                                                                   
	                                         
	            
	                                                       
                                           
  

	/// As [`publish`](Self::publish), calling `evict(prev_seq, prev_entry)`
	/// with the previous occupant, if the slot still holds one, while the
	/// slot's write lock is held and before the occupant is replaced. A reader
	/// that finds the slot overwritten can therefore rely on anything `evict`
	/// recorded.
	pub(crate) fn publish_with(&self, seq: u64, entry: Arc<T>, evict: impl FnOnce(u64, &Arc<T>)) {
		let mut evict = Some(evict);
		let slot = self.slot(seq);
		// The sequence number this slot held one lap earlier, if any
		let previous = seq.checked_sub(self.capacity).filter(|p| *p >= self.start);
		let mut spins = 0;
		loop {
			let mut guard = slot.entry.write();
			let free = match previous {
				// First lap: nothing has ever been stored in this slot
				None => true,
				Some(p) => {
					slot.seq.load(Ordering::Relaxed) == p
						&& guard.as_ref().is_none_or(|e| e.is_complete())
				}
			};
			if free {
				if let (Some(p), Some(prev), Some(evict)) = (previous, guard.as_ref(), evict.take())
				{
					evict(p, prev);
				}
				let replaced = guard.replace(entry);
				slot.seq.store(seq, Ordering::Release);
				drop(guard);
				// Release the previous occupant outside the lock
				drop(replaced);
				return;
			}
			drop(guard);
			backoff(spins);
			spins += 1;
		}
	}

	/// Reads the entry published at `seq`.
	pub(crate) fn get(&self, seq: u64) -> SlotRead<Arc<T>> {
		self.read(seq, Arc::clone)
	}

	/// Inspects the entry published at `seq` under the slot's read lock.
	pub(crate) fn read<R>(&self, seq: u64, f: impl FnOnce(&Arc<T>) -> R) -> SlotRead<R> {
		let slot = self.slot(seq);
		// Lock-free fast path while the sequence is unpublished
		if slot.seq.load(Ordering::Acquire) < seq {
			return SlotRead::Pending;
		}
		let guard = slot.entry.read();
		// Stable under the read lock, so it describes `guard`
		let current = slot.seq.load(Ordering::Relaxed);
		match (current.cmp(&seq), guard.as_ref()) {
			(std::cmp::Ordering::Equal, Some(entry)) => SlotRead::Ready(f(entry)),
			// Released after retirement, or overwritten by a later lap
			(std::cmp::Ordering::Equal, None) | (std::cmp::Ordering::Greater, _) => SlotRead::Gone,
			(std::cmp::Ordering::Less, _) => SlotRead::Pending,
		}
	}

	/// Advances the contiguous published prefix as far as currently
	/// possible.
	pub(crate) fn advance_published(&self) {
		// Every sequence below this bound has been claimed
		let claimed = self.next.load(Ordering::Acquire);
		let mut cur = self.published.load(Ordering::Acquire);
		loop {
			let mut target = cur;
			// A slot only moves on to a later lap once its occupant was
			// published, so a later sequence number means ours was too
			while target + 1 < claimed && self.slot(target + 1).seq.load(Ordering::Acquire) > target
			{
				target += 1;
			}
			if target <= cur {
				return;
			}
			match self.published.compare_exchange_weak(
				cur,
				target,
				Ordering::SeqCst,
				Ordering::Acquire,
			) {
				Ok(_) => return,
				Err(actual) if actual >= target => return,
				Err(actual) => cur = actual,
			}
		}
	}

	/// Advances the contiguous completed prefix as far as currently
	/// possible. Never passes the published prefix.
	pub(crate) fn advance_completed(&self) {
		let published = self.published.load(Ordering::Acquire);
		let mut cur = self.completed.load(Ordering::Acquire);
		loop {
			let mut target = cur;
			while target < published {
				let complete = match self.read(target + 1, |e| e.is_complete()) {
					SlotRead::Ready(complete) => complete,
					// Only a complete occupant is ever overwritten or
					// released. A released slot is only reached from a
					// stale view of this prefix, which already passed it.
					SlotRead::Gone => true,
					SlotRead::Pending => false,
				};
				if !complete {
					break;
				}
				target += 1;
			}
			if target <= cur {
				return;
			}
			match self.completed.compare_exchange_weak(
				cur,
				target,
				Ordering::SeqCst,
				Ordering::Acquire,
			) {
				Ok(_) => return,
				Err(actual) if actual >= target => return,
				Err(actual) => cur = actual,
			}
		}
	}

	/// Raises the retired watermark `taken`. It releases nothing, however far it
	/// moves: [`release_retired`](Self::release_retired) does.
	///
	/// The caller must guarantee that no live or future conflict window
	/// reaches at or below `new_taken`. The watermark is also clamped to the
	/// completed prefix, which keeps released slots out of the completed
	/// prefix's own scan and makes every released entry a complete one.
	pub(crate) fn raise_taken(&self, new_taken: u64) {
		let new_taken = new_taken.min(self.completed());
		self.taken.fetch_max(new_taken, Ordering::SeqCst);
	}

	/// Releases the entries of up to `limit` slots that the retired watermark
	/// has passed, lowest first, so that retired slots stop pinning memory,
	/// and reports whether more are left.
	pub(crate) fn release_retired(&self, limit: u64) -> bool {
		let taken = self.taken();
		// Only the most recent lap of sequences can still hold an entry
		let from = self.released.load(Ordering::SeqCst).max(taken.saturating_sub(self.capacity));
		let to = taken.min(from.saturating_add(limit));
		for seq in (from + 1)..=to {
			self.release(seq);
		}
		// Releasing a slot twice is harmless, so concurrent callers need no more than this
		self.released.fetch_max(to, Ordering::SeqCst);
		to < taken
	}

	                                                                   
	            
	                                                    
                              
                                 
  

	/// Drops the entry of a retired sequence, keeping its sequence number.
	fn release(&self, seq: u64) {
		let slot = self.slot(seq);
		let mut guard = slot.entry.write();
		// A later lap may already own the slot
		if slot.seq.load(Ordering::Relaxed) == seq {
			let released = guard.take();
			drop(guard);
			drop(released);
		}
	}

	                                          
	            
	         
	                                       
                                       
  

	/// The contiguous completed prefix bound: every entry at or below it
	/// has published its merge version or aborted.
	#[inline]
	pub(crate) fn completed(&self) -> u64 {
		self.completed.load(Ordering::SeqCst)
	}

	/// The retired watermark.
	#[inline]
	pub(crate) fn taken(&self) -> u64 {
		self.taken.load(Ordering::SeqCst)
	}

	                                    
	            
	                                            
               
  

	                                                   
	            
	                                        
                                                                
  
}

            
           
                                   
                 
                         

              

               
           
                   
  

                           
                                 
                                   
   
  

                                               
                  
       
                               
    
  

                                                       
              
                                     
             
   
  

                                                           
                                   
  

                                                        
                                
  

                                       
                           
                           
  

                                                                      
              
                                                     
    
          
     
      
  

        
                                            
                                                           
                                                           
                                                           
                                                             
                                                              
  

        
                                                
                                             
                               
                               
                               
                                  
                                  
                              
  

        
                                                             
                                                        
                                            
                              
                                    
  

        
                                    
                                   
                       
                                    
                                   
                                           
                                                                 
                                        
  

        
                                               
                                   
                                                             
                                  
                                  
                           
                                  
                                  
                           
                                  
  

        
                                                    
                                   
                       
                                  
                 
                 
                                  
                                  
  

        
                                                     
                                   
                              
             
                         
                            
                                    
     
     
              
                                                
                                                
                 
                                  
                                  
                                                
                           
                                  
  

        
                                                          
                                   
                       
                       
                                  
                 
                                  
                                                                   
                           
                                  
                                  
                                  
                 
                                  
  

        
                                         
                                   
                                     
                        
                                   
                  
                                   
                                   
   
                              
                                                               
                                                
                                            
   
                                         
                                                                          
   
  

        
                                                          
                                                               
                                                                
                                                                  
                                                                   
                      
                                             
                          
                
                                
                          
                                 
                          
                                     
     
     
    
           
                                                                  
                                        
                         
                 
                                    
                                     
                                     
                                    
                                                 
  

        
                                                         
                                                                      
                                                                 
                                                          
                                             
                                         
                                              
                       
                                  
                 
                                  
                                  
                
                                
                          
                         
                                    
     
     
    
           
                                                                  
                                                           
                 
                                  
                                           
                                      
                 
                                       
                                       
                                         
  

        
                                                         
                                                                  
                                      
                                   
                 
                        
                                   
   
                                 
                 
                                  
                                  
  

                                                                      
                                                  
                 
                        
                                   
   
                
  

        
                                  
                                   
                       
                        
                              
                        
                              
                        
                              
  

        
                                              
                                   
                       
                                 
                        
                                 
                  
                                                                            
   
                                           
                                           
                                                   
                 
                                  
                                  
  

        
                                    
                                   
                       
                      
                              
                                 
                                           
  

        
                                                             
                                    
                        
                       
                                    
                                  
                                  
                                             
                                    
                                 
                                            
                                     
                                 
                                     
                               
  

        
                                                  
                                   
                       
                      
                                      
                                 
                                           
                                                             
                      
                                      
                                 
  

        
                                                        
                                   
                        
                       
                                                                            
                                    
                                 
  

        
                                                       
                                   
                                            
                                  
                                   
                 
                                  
                        
                              
                                          
                                           
                                 
  

        
                                                
                                                                   
                                         
                                   
                       
                        
                                 
                       
                                           
                                           
                                  
  

        
                                                 
                                                               
                                   
                       
                        
                              
                                           
                                 
  

        
                                               
                                                                   
                                   
                        
                         
                               
                                 
  

        
                                                        
                                   
                       
                                                         
                        
                               
                       
                                                                        
                              
                                                                
                       
                                                                        
                                    
                                 
  

        
                                           
                                                                    
                                                                     
                                                                      
                 
                                    
    
          
    
    
                                       
     
          
        
    
                                                      
                                              
                
                                
                                
                          
                                         
                               
                                                              
                                               
                                                                 
       
      
                         
     
     
    
                 
                                
                                
                          
                                         
                                                            
                         
     
     
    
                                    
             
                                 
                           
                             
                           
                              
                                      
                     
                                                        
                                                                                  
                                           
                     
      
      
     
              
                    
                     
   
                                      
                         
                          
                 
                                   
                                      
                                      
                                                             
                                                                        
                                            
   
                            
                                 
  
 
