//! A fixed capacity single-producer, single-consumer (SPSC) lock-free queue.
//!
//! *Note:* This module requires atomic load and store instructions. On
//! targets where they're not natively available, they are emulated by the
                                                                        
//!
//! # Examples
//!
//! [`Queue`] can be used as a plain queue:
//!
       
                              
   
                                               
   
                                         
                                         
                                         
                                                           
   
                                         
       
//!
//! [`Queue::split`] can be used to split the queue into a [`Producer`]/[`Consumer`] pair.
//!
//! After splitting a `&'static mut Queue`, the resulting [`Producer`] and [`Consumer`]
//! can be moved into different execution contexts, e.g. threads, interrupt handlers, etc.
//!
//!
       
                                          
   
                    
                
          
          
     
   
               
                                                   
                                                         
                                                           
                                              
                             
          
   
                                                     
   
                                                                                                 
                                                                                        
                                    
                                         
   
              
                                      
                                              
                                              
                                        
             
                 
         
     
   
                                                                     
                                                                   
                             
   
             
   
                      
                                                
                
                                                
         
   
             
     
       
//!
//! # Benchmarks
//!
//! Measured on an ARM Cortex-M3 core running at 8 MHz and with zero flash wait cycles, compiled
//! with `-C opt-level=3`:
//!
//! | Method                         | Time |
//! |:-------------------------------|-----:|
//! | `Producer::<u8, _>::enqueue()` |   16 |
//! | `Queue::<u8, _>::enqueue()`    |   14 |
//! | `Consumer::<u8, _>::dequeue()` |   15 |
//! | `Queue::<u8, _>::dequeue()`    |   12 |
//!
//! - All execution times are in clock cycles (1 clock cycle = 125 ns).
//! - Execution time is *dependent* on `mem::size_of::<T>()`, as both operations include
//!   `ptr::read::<T>()` or `ptr::write::<T>()` in their successful path.
//! - The numbers reported correspond to the successful path, i.e. `dequeue` returning `Some` and
//!   `enqueue` returning `Ok`.
//!
//! # References
//!
                                                                                                                                       
                                                                                                                                              
//! ).

use core::{borrow::Borrow, cell::UnsafeCell, fmt, hash, mem::MaybeUninit, ptr};

#[cfg(not(feature = "portable-atomic"))]
use core::sync::atomic;
#[cfg(feature = "portable-atomic")]
use portable_atomic as atomic;

use atomic::{AtomicUsize, Ordering};

use crate::storage::{OwnedStorage, Storage, ViewStorage};

/// Base struct for [`Queue`] and [`QueueView`], generic over the [`Storage`].
///
/// In most cases you should use [`Queue`] or [`QueueView`] directly. Only use this
/// struct if you want to write code that's generic over both.
pub struct QueueInner<T, S: Storage> {
    // this is from where we dequeue items
    pub(crate) head: AtomicUsize,

    // this is where we enqueue new items
    pub(crate) tail: AtomicUsize,

    pub(crate) buffer: S::Buffer<UnsafeCell<MaybeUninit<T>>>,
}

/// A statically allocated single-producer, single-consumer queue with a capacity of `N - 1`
/// elements.
///
/// <div class="warning">
///
/// To get better performance, use a value for `N` that is a power of 2.
///
/// </div>
///
/// You will likely want to use [`split`](QueueInner::split) to create a producer-consumer pair.
pub type Queue<T, const N: usize> = QueueInner<T, OwnedStorage<N>>;

/// A [`Queue`] with dynamic capacity.
///
/// [`Queue`] coerces to `QueueView`. `QueueView` is `!Sized`, meaning it can only ever be used by
/// reference.
pub type QueueView<T> = QueueInner<T, ViewStorage>;

impl<T, const N: usize> Queue<T, N> {
    /// Creates an empty queue.
    pub const fn new() -> Self {
        const {
            assert!(N > 1);
        }

        Queue {
            head: AtomicUsize::new(0),
            tail: AtomicUsize::new(0),
            buffer: [const { UnsafeCell::new(MaybeUninit::uninit()) }; N],
        }
    }

    /// Used in `Storage` implementation
    pub(crate) fn as_view_private(&self) -> &QueueView<T> {
        self
    }

    /// Used in `Storage` implementation
    pub(crate) fn as_mut_view_private(&mut self) -> &mut QueueView<T> {
        self
    }
}

impl<T, S: Storage> QueueInner<T, S> {
    /// Get a reference to the `Queue`, erasing the `N` const-generic.
    pub fn as_view(&self) -> &QueueView<T> {
        S::as_queue_view(self)
    }

    /// Get a mutable reference to the `Queue`, erasing the `N` const-generic.
    pub fn as_mut_view(&mut self) -> &mut QueueView<T> {
        S::as_mut_queue_view(self)
    }

    #[inline]
    fn increment(&self, val: usize) -> usize {
        (val + 1) % self.n()
    }

    #[inline]
    fn n(&self) -> usize {
        self.buffer.borrow().len()
    }

    /// Returns the maximum number of elements the queue can hold.
    #[inline]
    pub fn capacity(&self) -> usize {
        self.n() - 1
    }

    /// Returns the number of elements in the queue.
    #[inline]
    pub fn len(&self) -> usize {
        let current_head = self.head.load(Ordering::Relaxed);
        let current_tail = self.tail.load(Ordering::Relaxed);

        current_tail
            .wrapping_sub(current_head)
            .wrapping_add(self.n())
            % self.n()
    }

    /// Returns whether the queue is empty.
    #[inline]
    pub fn is_empty(&self) -> bool {
        self.head.load(Ordering::Relaxed) == self.tail.load(Ordering::Relaxed)
    }

    /// Returns whether the queue is full.
    #[inline]
    pub fn is_full(&self) -> bool {
        self.increment(self.tail.load(Ordering::Relaxed)) == self.head.load(Ordering::Relaxed)
    }

    /// Iterates from the front of the queue to the back.
    pub fn iter(&self) -> Iter<'_, T> {
        Iter {
            rb: self.as_view(),
            index: 0,
            len: self.len(),
        }
    }

    /// Returns an iterator that allows modifying each value.
    pub fn iter_mut(&mut self) -> IterMut<'_, T> {
        let len = self.len();
        IterMut {
            rb: self.as_view(),
            index: 0,
            len,
        }
    }

    /// Adds an `item` to the end of the queue.
    ///
    /// Returns back the `item` if the queue is full.
    #[inline]
    pub fn enqueue(&mut self, item: T) -> Result<(), T> {
        unsafe { self.inner_enqueue(item) }
    }

    /// Returns the item in the front of the queue, or `None` if the queue is empty.
    #[inline]
    pub fn dequeue(&mut self) -> Option<T> {
        unsafe { self.inner_dequeue() }
    }

    /// Returns a reference to the item in the front of the queue without dequeuing it, or
    /// `None` if the queue is empty.
    ///
    /// # Examples
           
                                  
       
                                                     
                                                         
                                          
                            
                                              
                                                
                                          
           
    pub fn peek(&self) -> Option<&T> {
        if self.is_empty() {
            None
        } else {
            let head = self.head.load(Ordering::Relaxed);
            Some(unsafe { &*(self.buffer.borrow().get_unchecked(head).get() as *const T) })
        }
    }

    // The memory for enqueueing is "owned" by the tail pointer.
    //
    // NOTE: This internal function uses internal mutability to allow the [`Producer`] to enqueue
    // items without doing pointer arithmetic and accessing internal fields of this type.
    unsafe fn inner_enqueue(&self, val: T) -> Result<(), T> {
        let current_tail = self.tail.load(Ordering::Relaxed);
        let next_tail = self.increment(current_tail);

        if next_tail == self.head.load(Ordering::Acquire) {
            Err(val)
        } else {
            (self.buffer.borrow().get_unchecked(current_tail).get()).write(MaybeUninit::new(val));
            self.tail.store(next_tail, Ordering::Release);

            Ok(())
        }
    }

    // The memory for enqueueing is "owned" by the tail pointer.
    //
    // NOTE: This internal function uses internal mutability to allow the [`Producer`] to enqueue
    // items without doing pointer arithmetic and accessing internal fields of this type.
    unsafe fn inner_enqueue_unchecked(&self, val: T) {
        let current_tail = self.tail.load(Ordering::Relaxed);

        (self.buffer.borrow().get_unchecked(current_tail).get()).write(MaybeUninit::new(val));
        self.tail
            .store(self.increment(current_tail), Ordering::Release);
    }

    /// Adds an `item` to the end of the queue, without checking if it's full.
    ///
    /// # Safety
    ///
    /// If the queue is full, this operation will leak a value (`T`'s destructor won't run on
    /// the value that got overwritten by `item`), *and* will allow the `dequeue` operation
    /// to create a copy of `item`, which could result in `T`'s destructor running on `item`
    /// twice.
    pub unsafe fn enqueue_unchecked(&mut self, item: T) {
        self.inner_enqueue_unchecked(item);
    }

    // The memory for dequeuing is "owned" by the head pointer.
    //
    // NOTE: This internal function uses internal mutability to allow the [`Consumer`] to dequeue
    // items without doing pointer arithmetic and accessing internal fields of this type.
    unsafe fn inner_dequeue(&self) -> Option<T> {
        let current_head = self.head.load(Ordering::Relaxed);

        if current_head == self.tail.load(Ordering::Acquire) {
            None
        } else {
            let v = (self.buffer.borrow().get_unchecked(current_head).get() as *const T).read();

            self.head
                .store(self.increment(current_head), Ordering::Release);

            Some(v)
        }
    }

    // The memory for dequeuing is "owned" by the head pointer.
    //
    // NOTE: This internal function uses internal mutability to allow the [`Consumer`] to dequeue
    // items without doing pointer arithmetic and accessing internal fields of this type.
    unsafe fn inner_dequeue_unchecked(&self) -> T {
        let current_head = self.head.load(Ordering::Relaxed);
        let v = (self.buffer.borrow().get_unchecked(current_head).get() as *const T).read();

        self.head
            .store(self.increment(current_head), Ordering::Release);

        v
    }

    /// Returns the item in the front of the queue, without checking if there is something in the
    /// queue.
    ///
    /// # Safety
    ///
    /// The queue must not be empty. Calling this on an empty queue causes [undefined behavior].
    ///
                                                                                                    
    pub unsafe fn dequeue_unchecked(&mut self) -> T {
        self.inner_dequeue_unchecked()
    }

    /// Splits a queue into producer and consumer endpoints.
    ///
    /// If you need this function in a `const` context,
    /// check out [`Queue::split_const`] and [`QueueView::split_const`].
    ///
    /// # Examples
    ///
    /// Create a queue and split it at runtime
    ///
           
                                    
                                                   
                                                         
                                      
                                                 
           
    ///
    /// Create a queue at compile time, split it at runtime,
    /// and pass it to an interrupt handler via a mutex.
    ///
           
                                
                                    
                                              
       
                                                                        
                                               
       
                        
                                
                                                                   
                                                                                     
                                                                               
                                 
             
                                    
                                                                                        
               
       
                                          
         
       
                   
                                
                              
                                                              
                                                                   
                                                      
                                             
                            
                                 
                     
                  
       
                                                  
                                                                   
                                        
                   
       
                 
              
       
                                
                        
       
                                        
         
           
    pub fn split(&mut self) -> (Producer<'_, T>, Consumer<'_, T>) {
        (
            Producer { rb: self.as_view() },
            Consumer { rb: self.as_view() },
        )
    }
}

impl<T, const N: usize> Queue<T, N> {
    /// Splits a queue into producer and consumer endpoints.
    ///
    /// Unlike [`Queue::split`](), this method can be used in a `const` context
    ///
    /// # Example
    ///
    /// Create and split a queue at compile time, and pass it to the main
    /// function and an interrupt handler via a mutex at runtime.
    ///
           
                                
       
                                    
                                                        
       
                    
                                                     
                                                     
             
                                                      
                                                            
                                     
                                                    
       
             
                                                  
                                                  
             
          
       
                        
                                
                                                              
                                                                                     
                                                                               
                                 
             
                                    
                                                                                    
               
       
                                          
         
       
                   
                                                                                                    
       
                                
                        
       
                                        
         
           
    pub const fn split_const(&mut self) -> (Producer<'_, T>, Consumer<'_, T>) {
        (Producer { rb: self }, Consumer { rb: self })
    }
}

impl<T> QueueView<T> {
    /// Splits a queue into producer and consumer endpoints.
    ///
    /// Unlike [`Queue::split`](), this method can be used in a `const` context
    ///
    /// # Example
    ///
    /// Create and split a queue at compile time, and pass it to the main
    /// function and an interrupt handler via a mutex at runtime.
    ///
           
                                
       
                                    
                                                                   
       
                    
                                                     
                                                     
             
                                                                          
                                                            
                                     
                                                    
       
             
                                                  
                                                  
             
          
       
                        
                                
                                                              
                                                                                     
                                                                               
                                 
             
                                    
                                                                                    
               
       
                                          
         
       
                   
                                                                                                    
       
                                
                        
       
                                        
         
           
    pub const fn split_const(&mut self) -> (Producer<'_, T>, Consumer<'_, T>) {
        (Producer { rb: self }, Consumer { rb: self })
    }
}

impl<T, const N: usize> Default for Queue<T, N> {
    fn default() -> Self {
        Self::new()
    }
}

impl<T, const N: usize> Clone for Queue<T, N>
where
    T: Clone,
{
    fn clone(&self) -> Self {
        let mut new: Self = Self::new();

        for s in self.iter() {
            // SAFETY: `new.capacity() == self.capacity() >= self.len()`,
            // so no overflow is possible.
            unsafe {
                new.enqueue_unchecked(s.clone());
            }
        }

        new
    }
}

impl<T, S, S2> PartialEq<QueueInner<T, S2>> for QueueInner<T, S>
where
    T: PartialEq,
    S: Storage,
    S2: Storage,
{
    fn eq(&self, other: &QueueInner<T, S2>) -> bool {
        self.len() == other.len() && self.iter().zip(other.iter()).all(|(v1, v2)| v1 == v2)
    }
}

impl<T, S: Storage> Eq for QueueInner<T, S> where T: Eq {}

/// An iterator over the items of a queue.
pub struct Iter<'a, T> {
    rb: &'a QueueView<T>,
    index: usize,
    len: usize,
}

impl<T> Clone for Iter<'_, T> {
    fn clone(&self) -> Self {
        Self {
            rb: self.rb,
            index: self.index,
            len: self.len,
        }
    }
}

/// An iterator over the items of a queue.
pub struct IterMut<'a, T> {
    rb: &'a QueueView<T>,
    index: usize,
    len: usize,
}
impl<'a, T> Iterator for Iter<'a, T> {
    type Item = &'a T;

    fn next(&mut self) -> Option<Self::Item> {
        if self.index < self.len {
            let head = self.rb.head.load(Ordering::Relaxed);

            let i = (head + self.index) % self.rb.n();
            self.index += 1;

            Some(unsafe { &*(self.rb.buffer.borrow().get_unchecked(i).get() as *const T) })
        } else {
            None
        }
    }
}

impl<'a, T> Iterator for IterMut<'a, T> {
    type Item = &'a mut T;

    fn next(&mut self) -> Option<Self::Item> {
        if self.index < self.len {
            let head = self.rb.head.load(Ordering::Relaxed);

            let i = (head + self.index) % self.rb.n();
            self.index += 1;

            Some(unsafe { &mut *self.rb.buffer.borrow().get_unchecked(i).get().cast::<T>() })
        } else {
            None
        }
    }
}

impl<T> DoubleEndedIterator for Iter<'_, T> {
    fn next_back(&mut self) -> Option<Self::Item> {
        if self.index < self.len {
            let head = self.rb.head.load(Ordering::Relaxed);

            // self.len > 0, since it's larger than self.index > 0
            let i = (head + self.len - 1) % self.rb.n();
            self.len -= 1;
            Some(unsafe { &*(self.rb.buffer.borrow().get_unchecked(i).get() as *const T) })
        } else {
            None
        }
    }
}

impl<T> DoubleEndedIterator for IterMut<'_, T> {
    fn next_back(&mut self) -> Option<Self::Item> {
        if self.index < self.len {
            let head = self.rb.head.load(Ordering::Relaxed);

            // self.len > 0, since it's larger than self.index > 0
            let i = (head + self.len - 1) % self.rb.n();
            self.len -= 1;
            Some(unsafe { &mut *self.rb.buffer.borrow().get_unchecked(i).get().cast::<T>() })
        } else {
            None
        }
    }
}

impl<T, S: Storage> Drop for QueueInner<T, S> {
    fn drop(&mut self) {
        for item in self {
            unsafe {
                ptr::drop_in_place(item);
            }
        }
    }
}

impl<T, S> fmt::Debug for QueueInner<T, S>
where
    T: fmt::Debug,
    S: Storage,
{
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.debug_list().entries(self.iter()).finish()
    }
}

impl<T, S> hash::Hash for QueueInner<T, S>
where
    T: hash::Hash,
    S: Storage,
{
    fn hash<H: hash::Hasher>(&self, state: &mut H) {
        // iterate over self in order
        for t in self.iter() {
            hash::Hash::hash(t, state);
        }
    }
}

impl<'a, T, S: Storage> IntoIterator for &'a QueueInner<T, S> {
    type Item = &'a T;
    type IntoIter = Iter<'a, T>;

    fn into_iter(self) -> Self::IntoIter {
        self.iter()
    }
}

impl<'a, T, S: Storage> IntoIterator for &'a mut QueueInner<T, S> {
    type Item = &'a mut T;
    type IntoIter = IterMut<'a, T>;

    fn into_iter(self) -> Self::IntoIter {
        self.iter_mut()
    }
}

/// A consumer; it can dequeue items from the queue.
///
/// **Note:** The consumer semantically owns the `head` pointer of the queue.
pub struct Consumer<'a, T> {
    rb: &'a QueueView<T>,
}

unsafe impl<T> Send for Consumer<'_, T> where T: Send {}

/// A producer; it can enqueue items into the queue.
///
/// **Note:** The producer semantically owns the `tail` pointer of the queue.
pub struct Producer<'a, T> {
    rb: &'a QueueView<T>,
}

unsafe impl<T> Send for Producer<'_, T> where T: Send {}

impl<T> Consumer<'_, T> {
    /// Returns the item in the front of the queue, or `None` if the queue is empty.
    #[inline]
    pub fn dequeue(&mut self) -> Option<T> {
        unsafe { self.rb.inner_dequeue() }
    }

    /// Returns the item in the front of the queue, without checking if there are elements in the
    /// queue.
    ///
    /// # Safety
    ///
    /// See [`Queue::dequeue_unchecked`].
    #[inline]
    pub unsafe fn dequeue_unchecked(&mut self) -> T {
        self.rb.inner_dequeue_unchecked()
    }

    /// Returns if there are any items to dequeue. When this returns `true`, at least the
    /// first subsequent dequeue will succeed.
    #[inline]
    pub fn ready(&self) -> bool {
        !self.rb.is_empty()
    }

    /// Returns the number of elements in the queue.
    #[inline]
    pub fn len(&self) -> usize {
        self.rb.len()
    }

    /// Returns whether the queue is empty.
    ///
    /// # Examples
    ///
           
                                  
       
                                                     
                                                         
                                     
           
    #[inline]
    pub fn is_empty(&self) -> bool {
        self.len() == 0
    }

    /// Returns the maximum number of elements the queue can hold.
    #[inline]
    pub fn capacity(&self) -> usize {
        self.rb.capacity()
    }

    /// Returns the item in the front of the queue without dequeuing, or `None` if the queue is
    /// empty.
    ///
    /// # Examples
    ///
           
                                  
       
                                                     
                                                         
                                          
                            
                                              
                                                
                                          
           
    #[inline]
    pub fn peek(&self) -> Option<&T> {
        self.rb.peek()
    }
}

impl<T> Producer<'_, T> {
    /// Adds an `item` to the end of the queue, returns back the `item` if the queue is full.
    #[inline]
    pub fn enqueue(&mut self, item: T) -> Result<(), T> {
        unsafe { self.rb.inner_enqueue(item) }
    }

    /// Adds an `item` to the end of the queue, without checking if the queue is full.
    ///
    /// # Safety
    ///
    /// See [`Queue::enqueue_unchecked`].
    #[inline]
    pub unsafe fn enqueue_unchecked(&mut self, item: T) {
        self.rb.inner_enqueue_unchecked(item);
    }

    /// Returns if there is any space to enqueue a new item. When this returns true, at
    /// least the first subsequent enqueue will succeed.
    #[inline]
    pub fn ready(&self) -> bool {
        !self.rb.is_full()
    }

    /// Returns the number of elements in the queue.
    #[inline]
    pub fn len(&self) -> usize {
        self.rb.len()
    }

    /// Returns whether the queue is empty.
    ///
    /// # Examples
    ///
           
                                  
       
                                                     
                                                         
                                     
           
    #[inline]
    pub fn is_empty(&self) -> bool {
        self.len() == 0
    }

    /// Returns the maximum number of elements the queue can hold.
    #[inline]
    pub fn capacity(&self) -> usize {
        self.rb.capacity()
    }
}

            
           
                                  

                                           

                                               

                                                                       
                                                    

                                                                          
                                                    

                                                                          
                                                    

           
                      
                                    
                               

                                        

                                         
                    
                                                     
                                                     
             
                                                      
                                                            
                                     
                                                    

             
                                                  
                                                  
             
          
                                                                                            
                                                                                            

                                                           
                                                           

                                                 
                                                 
     

           
               
                                                 

                               

                               
                               

                               
                              
     

           
                
                                                 

                               

                               
                                

                               
                                
     

           
                                         
              
                                                 

                                

                               
                                

                               
                                

                               
                                          
                            
                                   
                                    
         
     

           
                                         
                       
                            
                                                 

                                  
                                   
         

                               
                                      
                                              
                                 
                                       
             
         
     

           
                 
                                                  

                                        

                           

                            

                                      

                              

                                         
     

           
                     
                                                    
     

           
               
                         
                        
                              
                        
                               
                 
                    
             
         

                                 
                                
                        
                               
                 
             
         

                                  

         
                                                          
                                                      
                                                      
                                 
         

                                        

         
                                                          
                                                      
                                                      
         

                                        
     

           
               
                                                 

                               
                              
                               
                               
                               

                                  

                                              
                                           
                                           
                                           
                                       
     

           
                            
                                                 

                               
                               
                               

                                  

                                           
                                                
                                           
                                       
                                            
     

           
                   
                                                 

                               
                               
                               

                                      

                                               
                                               
                                               
                                       
     

           
                                
                                                 

                               
                               
                               

                                      

                                               
                                                    
                                               
                                       
                                            
     

           
                      
                                                 

                               
                               
                               
                              
                              
                              
                               
                               

                                
     

           
                     
                                                 
                                        
                            
                           

                              

                           
                           

                              

                           
                            

                             

                           
                           

                             

                            
                           
     

           
                
                                                  
                                
                                
                               
                                
                              
                                                   
                                         
                                                                     
     

           
             
                                                
                                         
                                                  
                                
                                
                               
                                
                                                  
                                
                                
                            
                            
                            
                                      
                                
                            
                                
                            
                                     
                            
                            
     

           
                        
                                                
                                         
                   
                                                      
                                    
                                    
                                   
                                    
               
          
                   
                                                      
                                    
                                    
               
          
                     
                                                           
                                   
                            
          
                     
                                                           
                                   
                            
          
                                 
     
 
