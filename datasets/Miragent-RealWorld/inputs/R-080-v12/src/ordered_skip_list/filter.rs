//! Predicate-based filtering methods for [`OrderedSkipList`](super::OrderedSkipList):
//! `retain`, `dedup`, `dedup_by`, `dedup_by_key`.

use crate::{
    comparator::Comparator, level_generator::LevelGenerator, node::Node,
    ordered_skip_list::OrderedSkipList,
};

impl<T, C: Comparator<T>, G: LevelGenerator, const N: usize> OrderedSkipList<T, N, C, G> {
    /// Retains only the elements specified by the predicate.
    ///
    /// In other words, removes all elements `e` for which `f(&e)` returns
    /// `false`. The elements are visited in ascending order and, in the
    /// kept subset, their relative (sorted) order is preserved.
    ///
    /// Note: `retain_mut` is not provided because mutating elements in-place
    /// could break the ordering invariant.
    ///
    /// This operation is `$O(n)$`: every element is visited once.
    ///
    /// # Examples
    ///
               
                                                         
       
                                                     
                        
                           
         
                                     
                                                                 
                                      
           
    #[expect(
        clippy::expect_used,
        clippy::missing_panics_doc,
        reason = "`value()` returns None only for the head sentinel, which is never \
                  visited in the data-node walk; the expect fires only on invariant violations"
    )]
    #[expect(
        clippy::multiple_unsafe_ops_per_block,
        reason = "calling filter_rebuild (unsafe fn) and dereferencing cur inside the keep \
                  closure are provably disjoint"
    )]
    #[inline]
    pub fn retain<F>(&mut self, mut f: F)
    where
        F: FnMut(&T) -> bool,
    {
        if self.is_empty() {
            return;
        }

        // SAFETY: All raw pointers originate from heap allocations owned by
        // this OrderedSkipList.  We hold &mut self so no other reference to
        // any node exists.  The closure reads the value and returns before any
        // structural mutation occurs.
        let (new_rank, new_tail) = unsafe {
            Node::filter_rebuild(
                self.head,
                |cur| {
                    // SAFETY: cur is a live, heap-allocated data node.
                    f((*cur).value().expect("data node has a value"))
                },
                |_| {},
            )
        };
        self.tail = new_tail;
        self.len = new_rank;
    }

    /// Removes all but the first of consecutive equal elements as determined
    /// by a predicate.
    ///
    /// The `same_bucket` predicate receives mutable references to two
    /// consecutive elements, `(later, earlier)`, and returns `true` if
    /// `later` should be removed. The `later` element may be mutated before
    /// the predicate returns; it is dropped when the predicate returns `true`.
    ///
    /// This matches the semantics of [`Vec::dedup_by`].
    ///
    /// Because `OrderedSkipList` keeps elements in sorted order, all
    /// occurrences of equal values are always adjacent, so this method
    /// effectively removes **all** duplicates when used with an equality
    /// predicate (see [`dedup`](OrderedSkipList::dedup)).
    ///
    /// # Note on `b` mutation
    ///
    /// Mutating the *retained* element `b` in a way that changes its sorted
    /// position leaves the list in an inconsistent state. Only mutate `a`
    /// (the element being dropped) or mutate `b` in a way that preserves its
    /// relative order.
    ///
    /// This operation is `$O(n)$`.
    ///
    /// # Examples
    ///
               
                                                         
       
                                                        
                                        
                                       
         
                                                        
                                                                    
                                              
           
    #[expect(
        clippy::expect_used,
        clippy::missing_panics_doc,
        reason = "`value_mut()` returns None only for the head sentinel, which is never \
                  visited in the data-node walk; the expect fires only on invariant violations"
    )]
    #[expect(
        clippy::multiple_unsafe_ops_per_block,
        reason = "calling filter_rebuild (unsafe fn) and dereferencing cur and prev_ptr inside \
                  the keep closure are provably disjoint heap operations"
    )]
    #[inline]
    pub fn dedup_by<F>(&mut self, mut same_bucket: F)
    where
        F: FnMut(&mut T, &mut T) -> bool,
    {
        if self.len() <= 1 {
            return;
        }

        // Pointer to the last kept node, used for comparison inside the closure.
        let mut prev_kept: Option<*mut Node<T, N>> = None;

        // SAFETY: All raw pointers originate from heap allocations owned by
        // this OrderedSkipList.  We hold &mut self so no other reference to
        // any node exists.  The keep closure calls value_mut() on two distinct
        // raw node pointers, producing non-aliasing exclusive references
        // because each node is a separately heap-allocated Box.  The closure
        // returns before any structural mutation occurs.
        let (new_rank, new_tail) = unsafe {
            Node::filter_rebuild(
                self.head,
                |cur| {
                    let keep = match prev_kept {
                        None => true,
                        Some(prev_ptr) => {
                            // SAFETY: cur and prev_ptr point to distinct, live,
                            // heap-allocated Nodes; their value_mut references do not alias.
                            let a: &mut T = (*cur).value_mut().expect("data node has a value");
                            let b: &mut T = (*prev_ptr).value_mut().expect("data node has a value");
                            !same_bucket(a, b)
                        }
                    };
                    if keep {
                        prev_kept = Some(cur);
                    }
                    keep
                },
                |_| {},
            )
        };
        self.tail = new_tail;
        self.len = new_rank;
    }

    /// Removes all but the first of consecutive equal elements.
    ///
    /// Equivalent to [`dedup_by`](OrderedSkipList::dedup_by) with a predicate
    /// that compares elements using [`PartialEq`].
    ///
    /// Because `OrderedSkipList` keeps elements in sorted order, all equal
    /// elements are always adjacent, so this effectively removes **all**
    /// duplicate values from the list.
    ///
    /// This operation is `$O(n)$`.
    ///
    /// # Examples
    ///
               
                                                         
       
                                                     
                                  
                           
         
                     
                                                                 
                                         
           
    #[inline]
    pub fn dedup(&mut self)
    where
        T: PartialEq,
    {
        self.dedup_by(|a, b| a == b);
    }

    /// Removes all but the first of consecutive elements for which a key
    /// function returns equal values.
    ///
    /// Equivalent to [`dedup_by`](OrderedSkipList::dedup_by) with a predicate
    /// that compares the keys derived from each element.
    ///
    /// Because `OrderedSkipList` keeps elements in sorted order, elements with
    /// the same key are always adjacent, so this effectively removes **all**
    /// elements with a duplicate key.
    ///
    /// This operation is `$O(n)$`.
    ///
    /// # Examples
    ///
               
                                                         
       
                                                     
                                           
                           
         
                                       
                                                                 
                                            
           
    #[inline]
    pub fn dedup_by_key<F, K>(&mut self, mut key: F)
    where
        F: FnMut(&mut T) -> K,
        K: PartialEq,
    {
        // Cache the key of the last retained element so `key` is called on it
        // exactly once, even if `key` mutates its argument.  This matches the
        // semantics of [`Vec::dedup_by_key`].
        let mut last_key: Option<K> = None;
        self.dedup_by(|a, b| {
            // `b` is the retained element; compute its key only on first use.
            let kb = last_key.get_or_insert_with(|| key(b));
            let ka = key(a);
            if ka == *kb {
                true // drop `a`
            } else {
                last_key = Some(ka); // `a` will be retained; cache its key
                false // keep `a`
            }
        });
    }
}

            
           
                                     

                                      

                   

           
                       
                                                     
                              
                                 
                               
                                 
     

           
                          
                                                     
                        
                           
         
                              
                                  
                                                           
                                         
     

           
                             
                                                     
                        
                           
         
                               
                                 
                                  
                                       
                                      
     

           
                               
                                                     
                        
                           
         
                 
                                                    
                                                                            
          
                                     
                                  
                                                           
                                   
     

           
                                        
                                                     
                        
                           
         
                 
                                                    
                                                                              
          
                                     
                                                           
                                      
     

           
                                  
                                                     
                        
                           
         
                 
                                                    
                                                                            
          
                                     
                                                    
                                                           
                                                              
                                  
     

           
                                     
                                                     
                        
                              
                                  
                                            
                                           
     

           
                                        
                                                     
                        
                               
                                 
                                       
                                      
     

           
                                      
                                                     
                        
                           
         
                                 
                                          
                                  
     

           
                                         
                                                     
                        
                           
         
                 
                                                    
                                                                            
          
                                     
                                
                                                           
                                   
     

           
                                                 
                                                     
                       
                           
                           
                           
         
                                
                                  
                                                           
                                            
     

                  

           
                      
                                                     
                     
                                 
     

           
                       
                                                     
                        
                     
                                  
                                            
                                           
     

           
                         
                                                     
                       
                           
         
                     
                                  
                                                           
                             
     

           
                              
                                                     
                               
                           
         
                     
                                  
                                                           
                                      
     

           
                                       
                                                                                   
                                                     
                                     
                           
         
                     
                                  
                                                           
                                   
     

           
                                
                                                     
                       
                           
                           
                           
         
                     
                                                           
                                   
     

           
                                 
                                                     
                                           
                           
         
                     
                                    
                                               
                                                                
                                       
                                                    
                                                       
         
                                                            
     

           
                                     
                                                     
                                  
                           
         
                     
                                          
                                  
     

                     

           
                                    
                                                        
                                        
                                      
         
                                                                              
                                                        
                                                          
                                        
     

           
                         
                                                     
                                     
                                 
     

                         

           
                             
                                                     
                 
                                     
                                                    
                                                                                       
          
                                       
                                 
     

           
                                                                     
                                                                               
                                                                               
                                                                       
                            
                                                     
                       
                           
         
                               
                       
                   
             
           
                                  
                                                           
                             
     

           
                                      
                                                     
                                           
                           
         
                 
                                     
                                                    
                                                                                       
          
                                       
                                                           
                                      
     
 
