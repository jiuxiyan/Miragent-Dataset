//! A priority queue implemented with a binary heap.
//!
//! Insertion and popping the largest element have *O*(log n) time complexity.
//! Checking the smallest/largest element is *O*(1).

// TODO not yet implemented
// Converting a vector to a binary heap can be done in-place, and has *O*(n) complexity. A binary
// heap can also be converted to a sorted vector in-place, allowing it to be used for an
// *O*(n log n) in-place heapsort.

use core::{
    cmp::Ordering,
    fmt,
    marker::PhantomData,
    mem::{self, ManuallyDrop},
    ops::{Deref, DerefMut},
    ptr, slice,
};

#[cfg(feature = "zeroize")]
use zeroize::Zeroize;

use crate::vec::{OwnedVecStorage, Vec, VecInner, VecStorage, ViewVecStorage};

/// Min-heap
pub enum Min {}

/// Max-heap
pub enum Max {}

/// The binary heap kind: min-heap or max-heap
pub trait Kind: private::Sealed {
    #[doc(hidden)]
    fn ordering() -> Ordering;
}

impl Kind for Min {
    fn ordering() -> Ordering {
        Ordering::Less
    }
}

impl Kind for Max {
    fn ordering() -> Ordering {
        Ordering::Greater
    }
}

/// Sealed traits
mod private {
    pub trait Sealed {}
}

impl private::Sealed for Max {}
impl private::Sealed for Min {}

/// Base struct for [`BinaryHeap`] and [`BinaryHeapView`], generic over the [`VecStorage`].
///
/// In most cases you should use [`BinaryHeap`] or [`BinaryHeapView`] directly. Only use this
/// struct if you want to write code that's generic over both.
#[cfg_attr(
    feature = "zeroize",
    derive(Zeroize),
    zeroize(bound = "T: Zeroize, S: Zeroize")
)]
pub struct BinaryHeapInner<T, K, S: VecStorage<T> + ?Sized> {
    pub(crate) _kind: PhantomData<K>,
    pub(crate) data: VecInner<T, usize, S>,
}

/// A priority queue implemented with a binary heap.
///
/// This can be either a min-heap or a max-heap.
///
/// It is a logic error for an item to be modified in such a way that the item's ordering relative
/// to any other item, as determined by the `Ord` trait, changes while it is in the heap. This is
/// normally only possible through `Cell`, `RefCell`, global state, I/O, or unsafe code.
///
       
                                                 
   
                                                            
   
                                                                          
                                                    
                                  
   
                               
                          
                          
                          
   
                                                          
                                      
   
                                         
                              
   
                                                                               
                      
                    
                          
     
   
                                                                      
                                    
                                    
                                    
                                 
   
                                                    
                 
   
                                    
                            
       
pub type BinaryHeap<T, K, const N: usize> = BinaryHeapInner<T, K, OwnedVecStorage<T, N>>;

/// A priority queue implemented with a binary heap.
///
/// This can be either a min-heap or a max-heap.
///
/// It is a logic error for an item to be modified in such a way that the item's ordering relative
/// to any other item, as determined by the `Ord` trait, changes while it is in the heap. This is
/// normally only possible through `Cell`, `RefCell`, global state, I/O, or unsafe code.
///
       
                                                                 
   
                                                                   
                                                             
   
                                                                          
                                                    
                                  
   
                               
                          
                          
                          
   
                                                          
                                      
   
                                         
                              
   
                                                                               
                      
                     
                          
     
   
                                                                      
                                    
                                    
                                    
                                 
   
                                                    
                 
   
                                    
                            
       
pub type BinaryHeapView<T, K> = BinaryHeapInner<T, K, ViewVecStorage<T>>;

impl<T, K, const N: usize> BinaryHeap<T, K, N> {
    /* Constructors */
    /// Creates an empty `BinaryHeap` as a $K-heap.
    ///
           
                                                     
       
                                                
                                                                
                              
       
                                                        
                                                                     
           
    pub const fn new() -> Self {
        Self {
            _kind: PhantomData,
            data: Vec::new(),
        }
    }
}

impl<T, K, const N: usize> BinaryHeap<T, K, N> {
    /// Returns the underlying `Vec<T,N>`. Order is arbitrary and time is *O*(1).
    pub fn into_vec(self) -> Vec<T, N, usize> {
        self.data
    }
}

impl<T, K, S: VecStorage<T>> BinaryHeapInner<T, K, S> {
    /// Get a reference to the `BinaryHeap`, erasing the `N` const-generic.
    pub fn as_view(&self) -> &BinaryHeapView<T, K> {
        S::as_binary_heap_view(self)
    }
    /// Get a mutable reference to the `BinaryHeap`, erasing the `N` const-generic.
    pub fn as_mut_view(&mut self) -> &mut BinaryHeapView<T, K> {
        S::as_binary_heap_view_mut(self)
    }
}

impl<T, K, S: VecStorage<T> + ?Sized> BinaryHeapInner<T, K, S>
where
    T: Ord,
    K: Kind,
{
    /* Public API */
    /// Returns the capacity of the binary heap.
    pub fn capacity(&self) -> usize {
        self.data.capacity()
    }

    /// Drops all items from the binary heap.
    ///
           
                                                     
       
                                                                
                              
                              
       
                                  
       
                     
       
                                 
           
    pub fn clear(&mut self) {
        self.data.clear();
    }

    /// Returns the length of the binary heap.
    ///
           
                                                     
       
                                                                
                              
                              
       
                                  
           
    pub fn len(&self) -> usize {
        self.data.len()
    }

    /// Checks if the binary heap is empty.
    ///
           
                                                     
       
                                                                
       
                                 
       
                              
                              
                              
       
                                  
           
    pub fn is_empty(&self) -> bool {
        self.len() == 0
    }

    /// Checks if the binary heap is full.
    ///
           
                                                     
       
                                                                
       
                                 
       
                              
                              
                              
                              
       
                                
           
    pub fn is_full(&self) -> bool {
        self.len() == self.capacity()
    }

    /// Returns an iterator visiting all values in the underlying vector, in arbitrary order.
    ///
           
                                                     
       
                                                                
                              
                              
                              
                              
       
                                              
                              
                              
         
           
    pub fn iter(&self) -> slice::Iter<'_, T> {
        self.data.as_slice().iter()
    }

    /// Returns a mutable iterator visiting all values in the underlying vector, in arbitrary order.
    ///
    /// **WARNING** Mutating the items in the binary heap can leave the heap in an inconsistent
    /// state.
    pub fn iter_mut(&mut self) -> slice::IterMut<'_, T> {
        self.data.as_mut_slice().iter_mut()
    }

    /// Returns the *top* (greatest if max-heap, smallest if min-heap) item in the binary heap, or
    /// None if it is empty.
    ///
           
                                                     
       
                                                                
                                      
       
                              
                              
                              
                                          
           
    pub fn peek(&self) -> Option<&T> {
        self.data.as_slice().first()
    }

    /// Returns a mutable reference to the greatest item in the binary heap, or
    /// `None` if it is empty.
    ///
    /// Note: If the `PeekMut` value is leaked, the heap may be in an
    /// inconsistent state.
    ///
    /// # Examples
    ///
    /// Basic usage:
    ///
           
                                                     
       
                                                                
                                           
       
                     
                     
                     
         
                                                   
                     
         
       
                                          
           
    pub fn peek_mut(&mut self) -> Option<PeekMutInner<'_, T, K, S>> {
        if self.is_empty() {
            None
        } else {
            Some(PeekMutInner {
                heap: self,
                sift: true,
            })
        }
    }

    /// Removes the *top* (greatest if max-heap, smallest if min-heap) item from the binary heap and
    /// returns it, or None if it is empty.
    ///
           
                                                     
       
                                                                
                              
                              
       
                                        
                                        
                                     
           
    pub fn pop(&mut self) -> Option<T> {
        if self.is_empty() {
            None
        } else {
            Some(unsafe { self.pop_unchecked() })
        }
    }

    /// Removes the *top* (greatest if max-heap, smallest if min-heap) item from the binary heap and
    /// returns it, without checking if the binary heap is empty.
    ///
    /// # Safety
    ///
    /// The binary heap must not be empty.
    ///
    /// # Example
    ///
           
                                                     
       
                                                                
                       
       
                                                                                
                                                  
                            
                          
           
    pub unsafe fn pop_unchecked(&mut self) -> T {
        let mut item = self.data.pop_unchecked();

        if !self.is_empty() {
            mem::swap(&mut item, self.data.as_mut_slice().get_unchecked_mut(0));
            self.sift_down_to_bottom(0);
        }
        item
    }

    /// Pushes an item onto the binary heap.
    ///
           
                                                     
       
                                                                
                              
                              
                              
       
                                  
                                          
           
    pub fn push(&mut self, item: T) -> Result<(), T> {
        if self.data.is_full() {
            return Err(item);
        }

        unsafe { self.push_unchecked(item) }
        Ok(())
    }

    /// Pushes an item onto the binary heap without first checking if it's full.
    ///
    /// # Safety
    ///
    /// The binary heap must not be full.
    ///
    /// # Example
    ///
           
                                                     
       
                                                                
       
                                                                                 
                                           
                                  
                                           
           
    pub unsafe fn push_unchecked(&mut self, item: T) {
        let old_len = self.len();
        self.data.push_unchecked(item);
        self.sift_up(0, old_len);
    }

    /* Private API */
    fn sift_down_to_bottom(&mut self, mut pos: usize) {
        let end = self.len();
        let start = pos;
        unsafe {
            let mut hole = Hole::new(self.data.as_mut_slice(), pos);
            let mut child = 2 * pos + 1;
            while child < end {
                let right = child + 1;
                // compare with the greater of the two children
                if right < end && hole.get(child).cmp(hole.get(right)) != K::ordering() {
                    child = right;
                }
                hole.move_to(child);
                child = 2 * hole.pos() + 1;
            }
            pos = hole.pos;
        }
        self.sift_up(start, pos);
    }

    fn sift_up(&mut self, start: usize, pos: usize) -> usize {
        unsafe {
            // Take out the value at `pos` and create a hole.
            let mut hole = Hole::new(self.data.as_mut_slice(), pos);

            while hole.pos() > start {
                let parent = (hole.pos() - 1) / 2;
                if hole.element().cmp(hole.get(parent)) != K::ordering() {
                    break;
                }
                hole.move_to(parent);
            }
            hole.pos()
        }
    }
}

/// Hole represents a hole in a slice i.e. an index without valid value
/// (because it was moved from or duplicated).
/// In drop, `Hole` will restore the slice by filling the hole
/// position with the value that was originally removed.
struct Hole<'a, T> {
    data: &'a mut [T],
    /// `elt` is always `Some` from new until drop.
    elt: ManuallyDrop<T>,
    pos: usize,
}

impl<'a, T> Hole<'a, T> {
    /// Create a new Hole at index `pos`.
    ///
    /// Unsafe because pos must be within the data slice.
    #[inline]
    unsafe fn new(data: &'a mut [T], pos: usize) -> Self {
        debug_assert!(pos < data.len());
        let elt = ptr::read(data.get_unchecked(pos));
        Hole {
            data,
            elt: ManuallyDrop::new(elt),
            pos,
        }
    }

    #[inline]
    fn pos(&self) -> usize {
        self.pos
    }

    /// Returns a reference to the element removed.
    #[inline]
    fn element(&self) -> &T {
        &self.elt
    }

    /// Returns a reference to the element at `index`.
    ///
    /// Unsafe because index must be within the data slice and not equal to pos.
    #[inline]
    unsafe fn get(&self, index: usize) -> &T {
        debug_assert!(index != self.pos);
        debug_assert!(index < self.data.len());
        self.data.get_unchecked(index)
    }

    /// Move hole to new location
    ///
    /// Unsafe because index must be within the data slice and not equal to pos.
    #[inline]
    unsafe fn move_to(&mut self, index: usize) {
        debug_assert!(index != self.pos);
        debug_assert!(index < self.data.len());
        let ptr = self.data.as_mut_ptr();
        let index_ptr: *const _ = ptr.add(index);
        let hole_ptr = ptr.add(self.pos);
        ptr::copy_nonoverlapping(index_ptr, hole_ptr, 1);
        self.pos = index;
    }
}

/// Structure wrapping a mutable reference to the greatest item on a
/// `BinaryHeap`.
///
/// This `struct` is created by [`BinaryHeapInner::peek_mut`].
/// See its documentation for more.
pub struct PeekMutInner<'a, T, K, S>
where
    T: Ord,
    K: Kind,
    S: VecStorage<T> + ?Sized,
{
    heap: &'a mut BinaryHeapInner<T, K, S>,
    sift: bool,
}

/// Structure wrapping a mutable reference to the greatest item on a
/// `BinaryHeap`.
///
/// This `struct` is created by [`BinaryHeap::peek_mut`].
/// See its documentation for more.
pub type PeekMut<'a, T, K, const N: usize> = PeekMutInner<'a, T, K, OwnedVecStorage<T, N>>;

/// Structure wrapping a mutable reference to the greatest item on a
/// `BinaryHeap`.
///
/// This `struct` is created by [`BinaryHeapView::peek_mut`].
/// See its documentation for more.
pub type PeekMutView<'a, T, K> = PeekMutInner<'a, T, K, ViewVecStorage<T>>;

impl<T, K, S> Drop for PeekMutInner<'_, T, K, S>
where
    T: Ord,
    K: Kind,
    S: VecStorage<T> + ?Sized,
{
    fn drop(&mut self) {
        if self.sift {
            self.heap.sift_down_to_bottom(0);
        }
    }
}

impl<T, K, S> Deref for PeekMutInner<'_, T, K, S>
where
    T: Ord,
    K: Kind,
    S: VecStorage<T> + ?Sized,
{
    type Target = T;
    fn deref(&self) -> &T {
        debug_assert!(!self.heap.is_empty());
        // SAFE: PeekMut is only instantiated for non-empty heaps
        unsafe { self.heap.data.as_slice().get_unchecked(0) }
    }
}

impl<T, K, S> DerefMut for PeekMutInner<'_, T, K, S>
where
    T: Ord,
    K: Kind,
    S: VecStorage<T> + ?Sized,
{
    fn deref_mut(&mut self) -> &mut T {
        debug_assert!(!self.heap.is_empty());
        // SAFE: PeekMut is only instantiated for non-empty heaps
        unsafe { self.heap.data.as_mut_slice().get_unchecked_mut(0) }
    }
}

impl<T, K, S> PeekMutInner<'_, T, K, S>
where
    T: Ord,
    K: Kind,
    S: VecStorage<T> + ?Sized,
{
    /// Removes the peeked value from the heap and returns it.
    pub fn pop(mut this: Self) -> T {
        let value = this.heap.pop().unwrap();
        this.sift = false;
        value
    }
}

impl<T> Drop for Hole<'_, T> {
    #[inline]
    fn drop(&mut self) {
        // fill the hole again
        unsafe {
            let pos = self.pos;
            ptr::write(self.data.get_unchecked_mut(pos), ptr::read(&*self.elt));
        }
    }
}

impl<T, K, const N: usize> Default for BinaryHeap<T, K, N>
where
    T: Ord,
    K: Kind,
{
    fn default() -> Self {
        Self::new()
    }
}

impl<T, K, const N: usize> Clone for BinaryHeap<T, K, N>
where
    K: Kind,
    T: Ord + Clone,
{
    fn clone(&self) -> Self {
        Self {
            _kind: self._kind,
            data: self.data.clone(),
        }
    }
}

impl<T, K, S> fmt::Debug for BinaryHeapInner<T, K, S>
where
    K: Kind,
    T: Ord + fmt::Debug,
    S: VecStorage<T> + ?Sized,
{
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.debug_list().entries(self.iter()).finish()
    }
}

impl<'a, T, K, S> IntoIterator for &'a BinaryHeapInner<T, K, S>
where
    K: Kind,
    T: Ord,
    S: VecStorage<T> + ?Sized,
{
    type Item = &'a T;
    type IntoIter = slice::Iter<'a, T>;

    fn into_iter(self) -> Self::IntoIter {
        self.iter()
    }
}

            
           
                                               

                                                      

                                                                            
                                                              
                                                              

           
                     
                                                                    
     

           
               
                     

         
                                                                         
                                                   
                                                   
                             
         

                                          

         
                                                                         
                                                   
                                                   
         

                                          

         
                                                                         
                                                   
                                                   
                             
         

                                          

         
                                                                         
                                                   
                                                   
         

                                          
     

           
                   
                     

                                                                     
                                               
                                               
                         

                                          

                             

                                          

                           

                                          
     

           
              
                                                       
                              
                              
                              
                               
                               
                               
                              
                               
                                

                   
                                                     
                                             
          

                                        

                   
                                                     
                                          
          

                                        
                                        
                                        
                                         
                                         
                                         
                                         
                                          
                                     

                                           

                              
                              
                               

         
                                                   
                     
         

                                        
                                        
                                         
                                     
     

           
              
                                                       
                              
                              
                              
                               
                               
                               
                              
                               
                                

                   
                                                     
                                             
          

                                          

                   
                                                     
                                        
          

                                         
                                         
                                         
                                         
                                        
                                        
                                        
                                        
                                     

                                           

                              
                              
                               

         
                                                   
                     
         

                                        
                                        
                                        
                                     
     

           
                               
                                   
                             

                                                       
                       
                                  
         

                                  
                                          

                                              
                       
                                  
     

                                                                                                  
         
     
                                           
                                           
                                          
         
     
 
