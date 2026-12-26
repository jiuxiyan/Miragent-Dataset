//! List-restructuring methods for [`SkipMap`](super::SkipMap):
//! `clear`, `append`, `split_off`, and `merge`.

use core::{cmp::Ordering, ptr::NonNull};

use super::SkipMap;
use crate::{
    comparator::{Comparator, ComparatorKey},
    level_generator::LevelGenerator,
    node::{
        Node,
        visitor::{OrdMutVisitor, Visitor},
    },
};

impl<K, V, const N: usize, C: Comparator<K>, G: LevelGenerator> SkipMap<K, V, N, C, G> {
    /// Removes all entries from the map.
    ///
    /// The comparator and level generator are preserved; entries can be
    /// inserted again immediately after calling `clear`.
    ///
    /// This operation is `$O(n)$`: all n entries must be dropped.
    ///
    /// # Examples
    ///
               
                                        
       
                                                  
                           
                           
                    
                                
                                 
           
    #[inline]
    pub fn clear(&mut self) {
        let max_levels = self.head_ref().level();
        // Drop the old sentinel in-place.  `Node::drop` iterates the entire
        // `next` chain and frees each node one at a time, so this is O(n) and
        // non-recursive regardless of map size.  Then write a fresh sentinel
        // into the same allocation.
        //
        // SAFETY: `self.head` is a live, exclusively-owned allocation;
        // `drop_in_place` drops the old `Node<(K,V), N>` (and its linked chain),
        // leaving the memory valid but uninitialized.
        unsafe { core::ptr::drop_in_place(self.head.as_ptr()) };
        // SAFETY: The allocation is still live after `drop_in_place`; `write`
        // initializes it with a fresh sentinel, and no destructor runs on the
        // `write` side.
        unsafe { self.head.as_ptr().write(Node::new(max_levels)) };
        self.tail = None;
        self.len = 0;
    }

    /// Moves all entries from `other` into `self`, leaving `other` empty.
    ///
    /// Entries from `other` are merged into `self` at their sorted key positions
    /// according to `self`'s comparator.  After the call `self` contains all
    /// entries from both maps in sorted order and `other` is empty.  If a key
    /// from `other` already exists in `self`, the value from `other` overwrites
    /// the value in `self`.
    ///
    /// When the key ranges are strictly disjoint (every key of `other` is
    /// strictly greater than every key of `self`, or every key of `other` is
    /// strictly less than every key of `self`), this runs in `$O(n+m)$` time.
    /// Otherwise, when the key ranges overlap (including when
    /// `self.last_key == other.first_key`), each entry of `other` is inserted
    /// individually in `$O(m \log(n+m))$` time.
    ///
    /// # Examples
    ///
               
                                        
       
                                                
                           
                             
       
                                                
                            
                            
       
                         
                              
                               
                                                         
                                       
           
    #[expect(
        clippy::expect_used,
        clippy::missing_panics_doc,
        reason = "tail/head nodes always have a value; expects fire only on invariant violations"
    )]
    #[expect(
        clippy::multiple_unsafe_ops_per_block,
        reason = "take_next_chain, set_head_next, and filter_rebuild touch provably disjoint \
                  heap nodes; splitting across blocks would require unsafe-crossing raw-pointer \
                  variables"
    )]
    #[inline]
    pub fn append(&mut self, other: &mut Self) {
        if other.is_empty() {
            return;
        }

        // Forward fast path: self is empty, or every key of other is strictly
        // greater than every key of self.  Splice other's chain after self's
        // tail and rebuild skip links in one O(n+m) pass.
        //
        // The condition is strictly `Less` (not `!= Greater`) so that when the
        // last key of self equals the first key of other, we fall through.
        // The slow path calls `insert`, which replaces the existing value,
        // matching the BTreeMap::append contract.
        let can_concat = self.is_empty()
            || self.tail.is_some_and(|tail_nn| {
                // SAFETY: tail_nn is a live data node owned by self; the
                // borrow ends before any mutation below.
                let self_last_key: &K = &unsafe { tail_nn.as_ref() }
                    .value()
                    .expect("tail node has a value")
                    .0;
                // SAFETY: other.head is a valid sentinel; next_as_ref returns
                // a short-lived shared reference that is not retained.
                let other_first_key: &K = &unsafe { other.head.as_ref() }
                    .next_as_ref()
                    .and_then(|n| n.value())
                    .expect("other is non-empty so its first data node has a value")
                    .0;
                self.comparator.compare(self_last_key, other_first_key) == Ordering::Less
            });

        if can_concat {
            // SAFETY: other.head is a valid head sentinel; we hold &mut other.
            let first_of_other = unsafe { (*other.head.as_ptr()).take_next_chain() };

            // Clear other.head's skip links: after take_next_chain they may
            // still point to nodes now belonging to self's chain.
            for link in other.head_mut().links_mut() {
                *link = None;
            }
            other.tail = None;
            other.len = 0;

            if let Some(first_nn) = first_of_other {
                let attach = self.tail.unwrap_or(self.head);
                // SAFETY: The attachment point (self.tail or self.head) has
                // next == None.  first_nn.prev was set to None by take_next_chain.
                unsafe { (*attach.as_ptr()).set_head_next(first_nn) };

                // Rebuild all skip links in one O(n+m) pass.
                //
                // SAFETY: self.head is exclusively owned; all reachable nodes
                // are live heap allocations with no other live references.
                let (new_len, new_tail) =
                    unsafe { Node::filter_rebuild(self.head, |_| true, |_| {}) };
                self.tail = new_tail;
                self.len = new_len;
            }
        } else {
            // Reverse fast path: every key of other is strictly less than every
            // key of self (other.last_key < self.first_key).  Prepend other's
            // chain before self's chain and rebuild skip links in one O(n+m)
            // pass.
            //
            // Uses strict Less (not != Greater) for the same reason as above:
            // equal-boundary keys must go through the slow path to replace.
            //
            // self is non-empty here (can_concat handles self.is_empty()).
            let other_tail_saved = other.tail;
            let can_prepend = other_tail_saved.is_some_and(|other_tail_nn| {
                // SAFETY: other_tail_nn is a live data node owned by other.
                let other_last_key: &K = &unsafe { other_tail_nn.as_ref() }
                    .value()
                    .expect("other tail node has a value")
                    .0;
                // SAFETY: self.head is a valid sentinel; next_as_ref returns a
                // short-lived shared reference that is not retained.
                let self_first_key: &K = &unsafe { self.head.as_ref() }
                    .next_as_ref()
                    .and_then(|n| n.value())
                    .expect("self is non-empty so its first data node has a value")
                    .0;
                self.comparator.compare(other_last_key, self_first_key) == Ordering::Less
            });

            if can_prepend {
                let other_tail_nn = other_tail_saved.expect("other is non-empty in this branch");

                // Detach other's chain and clear its sentinel's skip links.
                //
                // SAFETY: other.head is a valid head sentinel; we hold &mut other.
                let first_of_other = unsafe { (*other.head.as_ptr()).take_next_chain() };
                for link in other.head_mut().links_mut() {
                    *link = None;
                }
                other.tail = None;
                other.len = 0;

                // Detach self's existing chain so we can reattach it after
                // other's chain.
                //
                // SAFETY: self.head is a valid head sentinel; we hold &mut self.
                let first_of_self = unsafe { (*self.head.as_ptr()).take_next_chain() };

                if let Some(first_other_nn) = first_of_other {
                    // Wire: self.head -> other's chain -> self's old chain.
                    //
                    // SAFETY: self.head.next is None after take_next_chain.
                    // first_other_nn.prev was cleared by take_next_chain.
                    unsafe { (*self.head.as_ptr()).set_head_next(first_other_nn) };

                    if let Some(first_self_nn) = first_of_self {
                        // SAFETY: other_tail_nn.next is None (it was the tail
                        // of other's chain).  first_self_nn.prev was cleared
                        // by take_next_chain above.
                        unsafe { (*other_tail_nn.as_ptr()).set_head_next(first_self_nn) };
                    }

                    // Rebuild all skip links in one O(n+m) pass.
                    //
                    // SAFETY: self.head is exclusively owned; all reachable
                    // nodes are live heap allocations with no other live
                    // references.
                    let (new_len, new_tail) =
                        unsafe { Node::filter_rebuild(self.head, |_| true, |_| {}) };
                    self.tail = new_tail;
                    self.len = new_len;
                }
            } else {
                // Slow path: overlapping key ranges, insert each entry individually.
                while let Some((k, v)) = other.pop_first() {
                    self.insert(k, v);
                }
            }
        }
    }

    /// Splits the map at the given key, returning a new map containing all
    /// entries with key `>= key`.
    ///
    /// After the call, `self` retains all entries with key `< key`, and the
    /// returned map contains all entries with key `>= key`.
    ///
    /// # Examples
    ///
               
                                        
       
                                                
                           
                           
                             
                            
                            
       
                                
                                                           
                                                           
                                   
                                      
           
    #[expect(
        clippy::multiple_unsafe_ops_per_block,
        reason = "set_head_next is an unsafe fn called on a raw-pointer dereference; \
                  the two operations are on the same freshly allocated, exclusively-owned \
                  node and are provably disjoint from the take_next_chain and filter_rebuild \
                  calls above and below"
    )]
    #[inline]
    #[must_use]
    pub fn split_off<Q>(&mut self, key: &Q) -> Self
    where
        Q: ?Sized,
        C: Clone + ComparatorKey<K, Q>,
        G: Clone,
    {
        let max_levels = self.head_ref().level();

        // Use OrdMutVisitor to find the last node strictly < key.
        // The comparator projects entry.0 (the key) before comparing.
        //
        // `self.head` is `NonNull` (a `Copy` type) so copying it does not
        // borrow `self`.  The closure only borrows `self.comparator` (shared),
        // which is a distinct field.  Both borrows are released when `visitor`
        // is consumed by `into_parts()`.
        let pivot_nn = {
            let head = self.head;
            let cmp = |entry: &(K, V), q: &Q| self.comparator.compare_key(&entry.0, q);
            let mut visitor = OrdMutVisitor::new(head, key, cmp);
            visitor.traverse();
            let (current, found, _precursors) = visitor.into_parts();
            // `found=true`:  current = first node with key == split_key;
            //                pivot = the node just before it (prev()).
            // `found=false`: current = last node with key < split_key
            //                (or head if all keys >= split_key);
            //                pivot = current.
            if found {
                // SAFETY: `current` is a `NonNull` pointing to a live node in
                // `self`, returned by the visitor that traversed `self` while
                // it was exclusively borrowed. The node is heap-allocated and
                // valid for shared access here.
                unsafe { current.as_ref() }.prev().unwrap_or(head)
            } else {
                current
            }
        };

        // SAFETY: `Box::into_raw` transfers ownership; freed in `Drop`.
        let result_head =
            unsafe { NonNull::new_unchecked(Box::into_raw(Box::new(Node::new(max_levels)))) };
        let mut result = Self {
            head: result_head,
            tail: None,
            len: 0,
            comparator: self.comparator.clone(),
            generator: self.generator.clone(),
        };

        // Detach the ">= key" suffix from pivot_nn (the last node < key).
        //
        // SAFETY: `pivot_nn` is a valid, live node in this map (either the
        // head sentinel or a data node) for the duration of `&mut self`.  No
        // other live `&mut` references to any node exist.
        let first_nn = unsafe { (*pivot_nn.as_ptr()).take_next_chain() };

        if let Some(nn) = first_nn {
            // SAFETY: `result.head` is a freshly allocated, exclusively-owned
            // sentinel node.  `nn` is the first node of the detached chain
            // with no other live references.
            unsafe { (*result.head.as_ptr()).set_head_next(nn) };
        }

        // Rebuild skip links for both halves and compute their element counts.
        //
        // SAFETY: `self.head` is exclusively owned; every node reachable from
        // it is a live heap allocation with no other live references.
        let (self_len, self_tail) = unsafe { Node::filter_rebuild(self.head, |_| true, |_| {}) };
        // SAFETY: `result.head` is exclusively owned; every node reachable
        // from it is a live heap allocation with no other live references.
        let (result_len, result_tail) =
            unsafe { Node::filter_rebuild(result.head, |_| true, |_| {}) };

        self.tail = self_tail;
        self.len = self_len;
        result.tail = result_tail;
        result.len = result_len;

        result
    }

    /// Merges all entries from `other` into `self`, consuming `other`.
    ///
    /// For each entry `(key, value)` taken from `other` (in ascending key
    /// order):
    ///
    /// - If `self` does not contain `key`, the entry is inserted directly.
    /// - If `self` already contains `key`, `conflict(&key, existing, incoming)`
    ///   is called.  The returned value replaces the existing entry.
    ///
    /// The conflict closure receives the existing value by ownership (the
    /// existing entry is removed before the closure runs) and must return the
    /// value to store.
    ///
    /// This operation is `$O(m \log(n+m))$` where `m = other.len()`.
    ///
    /// # Examples
    ///
               
                                        
       
                                               
                        
                        
       
                                               
                         
                         
       
                                           
                                             
       
                                         
                                                      
                                          
                               
           
    #[inline]
    pub fn merge<F>(&mut self, other: Self, mut conflict: F)
    where
        F: FnMut(&K, V, V) -> V,
    {
        for (k, v) in other {
            if let Some(old_v) = self.remove_impl(&k).map(|(_, val)| val) {
                let merged = conflict(&k, old_v, v);
                self.insert(k, merged);
            } else {
                self.insert(k, v);
            }
        }
    }
}

            
           
                                     

                              

                  

           
                      
                                                 
                    
                                
                                 
     

           
                          
                                                  
                           
                           
                           
                    
                                
                                 
                                                
                                               
     

           
                         
                                                 
                        
                                  
         
                    
                                
                            
                                 
                                             
     

           
                           
                                                 
                       
                             
         
                    
                    
                                
     

                   

           
                             
                                               
                        
                                               
                         
                               
                              
     

           
                               
                                               
                                               
                        
                        
                         
                               
                              
                                                         
                                 
     

           
                                    
                                               
                        
                        

                                               
                        
                        

                         
                              
                               
                                                                             
                                                              
     

           
                                       
                                               
                        
                        

                                               
                        
                        

                         
                              
                               
                                                         
                                       
     

           
                                               
                                                                             
                                                                              
                                                                                
                                               
                        
                        

                                               
                                                  

                         
                              
                                                                              
                               
                                                                               
                                               
     

           
                            
                                               
                                               
                         
                              
                              
     

           
                                
                                               
                        
                           
         
                                               
                          
                           
         
                         
                                 
                              
                                                         
                                                    
                                   
     

           
                                            
                                                                            
                       
                                               
                        
                        

                                               
                        
                        

                         
                              
                               
                                                                             
                                                              
     

           
                                                  
                                                                              
                                                                               
                                                                 
                                               
                        
                        

                                               
                        
                                                   

                         
                              
                               
                                                                             
                                                      
     

           
                                        
                                               
                          
                           
         
                                               
                        
                           
         
                         
                                 
                              
                                                         
                                                    
                                   
     

                           

           
                                               
                                   

                                                         

                                                      
                                                                      
                         
                                  
         

                        
                                                    
                                        
                                      
                                                                                
                                                                                
                                                                                
                                                                                
                                                                                

                        
                                 
                                 
                                 
                                 
                                 
                                 
                                 
                                 
                                 
                                   
               
         
              
     

                      

           
                              
                                               
                                
                              
                              
     

           
                                  
                                                
                           
                           
                             
                            
                            

                                
                                                           
                                                           
                                   
                                      
     

           
                                   
                                               
                        
                           
         
                                                              
                              
                               
     

           
                                  
                                               
                        
                           
         
                                                                  
                               
                              
     

           
                              
                                               
                        
                           
         
                                
                              
                               
     

           
                             
                                               
                        
                           
         
                                
                               
                               
                                                        
     

           
                                
                                               
                               
                           
         
                                                               
                                
                                                           
                                                           
                                   
                                   
     

           
                                    
                                               
                        
                           
         
                               
                                 
                                                
     

           
                                     
                                               
                        
                           
         
                                 
                                                           
                                                           
                                                        
                                                         
     

                  

           
                            
                                               
                        
                                           
                                    
                               
                                         
     

           
                                
                                               
                                               
                        
                        
                                    
                               
                                                         
                                 
     

           
                            
                                               
                        
                        
                                               
                        
                        
                                    
                               
                                                         
                                       
     

           
                                
                                               
                        
                        
                                               
                         
                         
                                            
                                         
                                          
                                          
                               
     

           
                                          
                                                
                                
                                                
                                
                                    
                                                 
                               
     

           
                                          
                                                
                                
                                                
                                
                                    
                                                 
                               
     

           
                                      
                                               
                        
                                               
                       
                                
                                   
                               
                     
           
                                      
                                         
     

           
                             
                                               
                                               
                        
                           
                                 
         
                                            
                                
                            
                                                        
         
     

                                                

           
                                      
                                                           
                                          
                                           
                                           
                                         
                                                                               
                                            
                   
                      
                                               
                                     
                                         
          
                   
                 
                       
                                               
                                     
                                        
          
     
 
