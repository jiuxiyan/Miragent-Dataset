//! Element access methods for [`SkipList`](super::SkipList).
//!
//! Provides `get`, `get_mut`, `front`, `back`, `front_mut`, `back_mut`, and
//! the [`Index`](core::ops::Index) / [`IndexMut`](core::ops::IndexMut)
//! operators for position-based element access.

use core::ops::{Index, IndexMut};

use crate::{
    level_generator::LevelGenerator,
    node::{
        Node,
        visitor::{IndexVisitor, Visitor},
    },
    skip_list::SkipList,
};

impl<T, G: LevelGenerator, const N: usize> SkipList<T, N, G> {
    /// Returns a reference to the element at position `index`, or `None` if
    /// `index` is out of bounds.
    ///
    /// This operation is `$O(\log n)$` expected.
    ///
    /// # Examples
    ///
               
                                          
       
                                              
                           
                           
                           
                                           
                                           
                                           
                                      
           
    #[inline]
    #[must_use]
    pub fn get(&self, index: usize) -> Option<&T> {
        if index >= self.len {
            return None;
        }
        IndexVisitor::new(self.head_ref(), index.saturating_add(1))
            .traverse()
            .and_then(|node| node.value())
    }

    /// Returns a mutable reference to the element at position `index`, or
    /// `None` if `index` is out of bounds.
    ///
    /// This operation is `$O(\log n)$` expected.
    ///
    /// # Examples
    ///
               
                                          
       
                                              
                           
                           
                                          
                    
         
                                           
                                           
           
    #[inline]
    #[must_use]
    pub fn get_mut(&mut self, index: usize) -> Option<&mut T> {
        if index >= self.len {
            return None;
        }
        // SAFETY: index < self.len, so node_ptr_at returns a valid data node.
        // &mut self guarantees exclusive access; no other reference to this node
        // can exist.  The returned &mut T is bounded by &mut self's lifetime.
        unsafe { (*self.node_ptr_at(index).as_ptr()).value_mut() }
    }

    /// Returns a reference to the first element, or `None` if the list is
    /// empty.
    ///
    /// This operation is `$O(1)$`.
    ///
    /// # Examples
    ///
               
                                          
       
                                              
                                       
                          
                          
                                           
           
    #[inline]
    #[must_use]
    pub fn front(&self) -> Option<&T> {
        self.head_ref().next_as_ref()?.value()
    }

    /// Returns a mutable reference to the first element, or `None` if the
    /// list is empty.
    ///
    /// This operation is `$O(1)$`.
    ///
    /// # Examples
    ///
               
                                          
       
                                              
                           
                           
                                           
                    
         
                                            
                                           
           
    #[inline]
    #[must_use]
    pub fn front_mut(&mut self) -> Option<&mut T> {
        // SAFETY: `&mut self` guarantees exclusive access; `as_ref()` on the
        // head sentinel is valid for its lifetime.  `next()` returns the
        // stored `NonNull` directly, avoiding a Frozen provenance tag under
        // Tree Borrows.  The `?` propagates `None` when the list is empty.
        let front_ptr: *mut Node<T, N> = unsafe { self.head.as_ref().next()?.as_ptr() };
        // SAFETY: `front_ptr` is a live, exclusively-owned node derived
        // immediately above; the returned `&mut T` is bounded by `&mut self`.
        unsafe { (*front_ptr).value_mut() }
    }

    /// Returns a reference to the last element, or `None` if the list is
    /// empty.
    ///
    /// This operation is `$O(1)$`.
    ///
    /// # Examples
    ///
               
                                          
       
                                              
                                      
                          
                          
                                          
           
    #[inline]
    #[must_use]
    pub fn back(&self) -> Option<&T> {
        // SAFETY: self.tail is Some iff len > 0, an invariant maintained by all
        // mutating operations.  The pointer remains valid for the lifetime of &self.
        unsafe { self.tail?.as_ref().value() }
    }

    /// Returns a mutable reference to the last element, or `None` if the list
    /// is empty.
    ///
    /// This operation is `$O(1)$`.
    ///
    /// # Examples
    ///
               
                                          
       
                                              
                           
                           
                                          
                    
         
                                           
                                           
           
    #[inline]
    #[must_use]
    pub fn back_mut(&mut self) -> Option<&mut T> {
        // SAFETY: self.tail is Some iff len > 0, an invariant maintained by all
        // mutating operations.  &mut self guarantees exclusive access, so no
        // other reference to the tail node exists.  The returned &mut T is
        // bounded by &mut self's lifetime.
        unsafe { self.tail?.as_mut().value_mut() }
    }
}

// MARK: Index

impl<T, G: LevelGenerator, const N: usize> Index<usize> for SkipList<T, N, G> {
    type Output = T;

    /// Returns a reference to the element at `index`.
    ///
    /// # Panics
    ///
    /// Panics if `index >= self.len()`.
    ///
    /// # Examples
    ///
               
                                          
       
                                              
                           
                           
                           
                                
                                
           
    #[inline]
    #[expect(
        clippy::unwrap_used,
        reason = "index < self.len was just asserted, so get() always returns Some"
    )]
    fn index(&self, index: usize) -> &T {
        assert!(
            index < self.len,
            "index out of bounds: the len is {} but the index is {index}",
            self.len
        );
        self.get(index).unwrap()
    }
}

impl<T, G: LevelGenerator, const N: usize> IndexMut<usize> for SkipList<T, N, G> {
    /// Returns a mutable reference to the element at `index`.
    ///
    /// # Panics
    ///
    /// Panics if `index >= self.len()`.
    ///
    /// # Examples
    ///
               
                                          
       
                                              
                           
                           
                     
                                
                                
           
    #[inline]
    #[expect(
        clippy::unwrap_used,
        reason = "index < self.len was just asserted, so get_mut() always returns Some"
    )]
    fn index_mut(&mut self, index: usize) -> &mut T {
        assert!(
            index < self.len,
            "index out of bounds: the len is {} but the index is {index}",
            self.len
        );
        self.get_mut(index).unwrap()
    }
}

            
           
                                     

                               

                          

           
                         
                                          
                                      
     

           
                            
                                                         
                          
                          
                          
                                      
                                        
     

           
                    
                                                         
                           
                           
                           
                                           
     

           
                   
                                                         
                           
                           
                           
                                           
     

           
                     
                                                         
                           
                           
                           
                                           
     

           
                           
                         
                                                
                       
                              
         
                       
                                              
         
     

           
                             
                                                         
                           
                                           
                                      
     

           
                             
                                              
                                          
     

           
                                
                                                         
                          
                                          
                                           
     

           
                         
                                                         
                           
                           
                           

                                          
                     
         
                                            
                                           
                                           

                                          
                     
         
                                            
                                           
                                            

                                          
                     
         
                                            
                                            
                                            
     

           
                               
                         
                                                
                       
                              
         
                       
                                              
                            
             
         
                       
                                                     
         
     

                             

           
             
                                 
                                                                     
      
                      
                                                         
                           
                           
                           
                                
                                
                                
     

           
             
                                 
                                                                         
      
                          
                                                         
                           
                           
                           
                      
                      
                                 
                                
                                 
     

           
             
                                 
                                                                             
      
                                                                                      
                              
                                                         
                          
                          
                          
                    
     

           
             
                                 
                                                                                 
      
                                                                                      
                      
                                          
                    
     

           
             
                                 
                                                                                 
      
                                                                                      
                                  
                                                         
                          
                          
                          
                     
     

           
             
                                 
                                                                                     
      
                                
                                              
                            
                              
         
                                              
                                                     
                                
                               
     

                         

           
                      
                                          
                                       
     

           
                     
                                          
                                      
     

           
                       
                                              
                           
                                            
     

           
                      
                                              
                           
                                           
     

           
                                                     
                                              
                          
                                              
     

           
                                              
                                              
                           
                           
                           
                                            
     

           
                                            
                                              
                           
                           
                           
                                           
     

           
                                               
                                              
                           
                            
                                            
                                           
     

           
                                          
                                              
                          
                          
                           
                                                
                                           
                                          
     

           
                                          
                                              
                          
                          
                          
                                                      
                                           
                                          
     

           
                                           
                                              
                           
                           
                                                   
                                            
                                           
     

           
                                         
                                              
                           
                           
                                                  
                                            
                                           
     

           
                                       
                                              
                                           
     

           
                                      
                                              
                                          
     

           
                                                  
                                              
                          
                         
                                       
                                      
     

           
                                                
                                              
                          
                        
                                       
                                      
     

           
                                      
                                              
                          
                          
                          
                        
                                          
                        
                                          
     

           
                                        
                                              
                          
                          
                          
                         
                                           
                         
                                           
     

           
                                           
                                              
                          
                          
                                     
                                           
     

           
                                                
                                              
                          
                          
                          
                                     
                                          
     

           
                                         
                                              
                          
                          
                          
                                      
                                          
     

           
                                             
                                              
                          
                          
                          
                                        
                                          
     

           
                                        
                                                         
                            
                              
         
                                                          
     
 
