//! Wake plumbing for unicycle.
//!
//! We provide two different forms of wakers:
//!
//! * Stack allocated - A lightweight waker stored on the stack that converts into a waker owned
//!   by a [Shared] when cloned.
//! * [Shared]-owned [InternalWaker] - Takes full ownership of the plumbing necessary to
//!   wake the task from another thread. These must be stored in an [InternalWakers] collection
//!   that is owned by a [Shared] task structure.

#![warn(clippy::undocumented_unsafe_blocks)]

use std::cell::UnsafeCell;
use std::mem::ManuallyDrop;
use std::ptr::{self, NonNull};
use std::task::{Context, RawWaker, RawWakerVTable, Waker};

use crate::lock::RwLock;
use crate::task::Header;

/// Wrap the current context in one that updates the local WakeSet.
/// This takes the shared data by reference and uses `RefWaker::VTABLE`.
///
/// It works because we don't drop the waker inside of this function.
pub(crate) fn poll_with_ref<F, R>(header: NonNull<Header>, f: F) -> R
where
    F: FnOnce(&mut Context<'_>) -> R,
{
    // SAFETY: as_raw_waker() returns an object that upholds the right RawWaker contract.
    let waker = ManuallyDrop::new(unsafe { Waker::from_raw(header_to_raw_waker(header)) });
    let mut cx = Context::from_waker(&waker);
    f(&mut cx)
}

fn header_to_raw_waker(header: NonNull<Header>) -> RawWaker {
    const VTABLE: &RawWakerVTable = &RawWakerVTable::new(clone, wake, wake_by_ref, drop);

    unsafe fn clone(ptr: *const ()) -> RawWaker {
        (*ptr.cast::<Header>()).increment_ref();
        RawWaker::new(ptr, VTABLE)
    }

    unsafe fn wake(ptr: *const ()) {
        let header = NonNull::new_unchecked(ptr.cast_mut().cast::<Header>());

        {
            let header = header.as_ref();
            let shared = header.shared();
            shared.wake_set.wake(header.index());
            shared.waker.wake_by_ref();
        }

        if header.as_ref().decrement_ref() {
            Header::deallocate(header);
        }
    }

    unsafe fn wake_by_ref(ptr: *const ()) {
        let header = &*(ptr as *const Header);
        let shared = header.shared();
        shared.wake_set.wake(header.index());
        shared.waker.wake_by_ref();
    }

    unsafe fn drop(ptr: *const ()) {
        let header = NonNull::new_unchecked(ptr.cast_mut().cast::<Header>());

        if header.as_ref().decrement_ref() {
            Header::deallocate(header);
        }
    }

    RawWaker::new(header.as_ptr().cast_const().cast(), VTABLE)
}

pub(crate) struct SharedWaker {
    lock: RwLock,
    waker: UnsafeCell<Waker>,
}

impl SharedWaker {
    /// Construct a new shared waker.
    pub(crate) fn new() -> Self {
        Self {
            lock: RwLock::new(),
            waker: UnsafeCell::new(noop_waker()),
        }
    }

    /// Wake the shared waker by ref.
    pub(crate) fn wake_by_ref(&self) {
        if let Some(_guard) = self.lock.try_lock_shared() {
            // Safety: We can access the unsafe cell because we are holding the lock
            let waker = unsafe { &*self.waker.get() };
            waker.wake_by_ref();
        }
    }

    /// Swap out the current waker, dropping the one that was previously in
    /// place.
    ///
    /// Returns `true` if the waker was successfully swapped, or swapping is not
    /// necessary.
    ///
    /// Otherwise returns `false` and calling `wake_by_ref`, indicating that we
    /// want to try again.
    ///
    /// # Safety
    ///
    /// Caller must ensure that they are the only one who will attempt to lock
    /// the waker exclusively.
    pub(crate) unsafe fn swap(&self, waker: &Waker) -> bool {
        let shared_waker = self.waker.get();

        // Safety: No need to lock the shared waker exclusively to access an
        // immutable reference since the caller is assured to be the only one
        // trying to swap.
        if (*shared_waker).will_wake(waker) {
            return true;
        }

        if let Some(_guard) = self.lock.try_lock_exclusive_guard() {
            (*self.waker.get()).clone_from(waker);
            return true;
        }

        waker.wake_by_ref();
        false
    }
}

/// Create a waker which does nothing.
fn noop_waker() -> Waker {
    // Safety: noop_raw_waker() returns an object that upholds the right RawWaker contract.
    unsafe { Waker::from_raw(noop_raw_waker()) }
}

fn noop_raw_waker() -> RawWaker {
    return RawWaker::new(
        ptr::null(),
        &RawWakerVTable::new(noop_clone, noop_wake, noop_wake_by_ref, noop_drop),
    );

    fn noop_clone(_: *const ()) -> RawWaker {
        noop_raw_waker()
    }

    fn noop_wake(_: *const ()) {}

    fn noop_wake_by_ref(_: *const ()) {}

    fn noop_drop(_: *const ()) {}
}

            
          
                             
                                

                             

                                 
                        
                           
                 
                      
                    
                           
                                 

           
                      
                                      
                        

                                                       

                                     
     

           
                      
                        

                                  
                                

                    
                                               
                                                
                                                
                                               
             
         

                                  
                                                      
                                   
                                          
           
     

           
                           
                        
                                  
                                

                    
                                               
                                                
                                                
                                               
             
         

                                              
                                                      
                                   

                                         
           

                     
     

           
                      
                                                                               
                                    

                                  
                                                      

                                                    
                                                                                
                                                     

             
                                          
                                          
                                          
                                                                   
                                        
                                                         
                                       
                            
                                                     
                                                                           
                         
                                                                             
                                                                      
                                               
                         
                                     
                     
                     
             

                                                                 
                          
                           
                                                                           
                                 
                  
                               
              
                   

                                                                                                
              
                                                                                                  
                        
                             
                                                              
                                                                     
                                               
                                   
                     
             

                                                         
                                                               
                                        
                                    
                                                   
                                            
                                       
                     
                             
                                                                                                     
                                                                       
                                     
                     
                 
                 

                                                   
          
     

                                                                                              
                                          
                             
                          
                                                                  
                                     
     

                              
                                                       
                  
                                                                 
                                     
                                                                                             
                                                                                               
                                                                                         
                                 
                  
                                 
                                                                                                  
                              
                            
                                                                       
                     
                  
             
         
     

                                         
                        

                                                                                   
                                           
         
     

                                       
                            
                                       
         
     

                  
                                                                      
           
                                                                                  

                            
                           
                                             
                                        

                                                                 
                                   

                                   
                                      
                                
             
         

                                                             
                                                                      
                                                  
                                        

                                                               
                                      
                                                        
                                                     

                                            
                  
                                                  
                                                   
                                                    
                 
             
         
     
 
