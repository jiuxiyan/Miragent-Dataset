//! List-restructuring methods for [`SkipList`](super::SkipList):
//! `clear`, `truncate`, `split_off`, and `append`.

use core::ptr::NonNull;

use crate::{
    level_generator::LevelGenerator,
    node::{
        Node,
        link::Link,
        visitor::{IndexMutVisitor, Visitor},
    },
    skip_list::SkipList,
};

impl<T, G: LevelGenerator, const N: usize> SkipList<T, N, G> {
    /// Removes all elements from the list.
    ///
    /// The level generator is preserved; elements can be inserted again
    /// immediately after calling `clear`.
    ///
    /// This operation is `$O(n)$`: all n elements must be dropped.
    ///
    /// # Examples
    ///
               
                                          
       
                                              
                          
                          
                          
                     
                                 
                                  
           
    #[inline]
    pub fn clear(&mut self) {
        let max_levels = self.head_ref().level();
        // Drop the old sentinel in-place.  `Node::drop` iterates the entire
        // `next` chain and frees each node one at a time, so this is O(n) and
        // non-recursive regardless of list length.  Then write a fresh
        // sentinel into the same allocation.
        //
        // SAFETY: `self.head` is a live, exclusively-owned allocation;
        // `drop_in_place` drops the old `Node<T, N>` (and its linked chain),
        // leaving the memory valid but uninitialized.
        unsafe { core::ptr::drop_in_place(self.head.as_ptr()) };
        // SAFETY: The allocation is still live after `drop_in_place`; `write`
        // initializes it with a fresh sentinel; no destructor runs on the
        // `write` side.
        unsafe { self.head.as_ptr().write(Node::new(max_levels)) };
        self.tail = None;
        self.len = 0;
    }

    /// Shortens the list, keeping only the first `len` elements and dropping
    /// the rest.
    ///
    /// If `len >= self.len()`, this is a no-op.
    ///
    /// This operation is `$O(\log n + k)$` where k = `self.len() - len` is the
    /// number of elements removed: `$O(\log n)$` to locate the new tail and update
    /// the skip links, then `$O(k)$` to drop k values.
    ///
    /// # Examples
    ///
               
                                          
       
                                              
                        
                              
         
                         
                                  
                                          
                                          
                                          
                                      
           
    #[expect(
        clippy::indexing_slicing,
        reason = "l < max_levels = head.links.len(); every node in precursors[] was reached \
                  via a level-l link so its links.len() > l; all accesses are in bounds; \
                  l is used for both precursors[l] and links_mut()[l] so a plain index loop is \
                  the clearest expression"
    )]
    #[expect(
        clippy::multiple_unsafe_ops_per_block,
        reason = "link clearing and truncate_next touch provably disjoint heap nodes; \
                  splitting across blocks would require unsafe-crossing raw-pointer variables"
    )]
    #[inline]
    pub fn truncate(&mut self, len: usize) {
        if len >= self.len {
            return;
        }
        if len == 0 {
            self.clear();
            return;
        }

        // 0 < len < self.len: keep elements at ranks 1..=len; drop the rest.
        let max_levels = self.head_ref().level();

        // IndexMutVisitor with target = len advances directly to the node at rank len.
        // `current` from into_parts() is the new tail node itself.
        // into_parts() releases the &mut borrow.
        let (new_tail_node, precursors, _) = {
            let mut visitor = IndexMutVisitor::new(self.head, len);
            visitor.traverse();
            visitor.into_parts()
        };

        // SAFETY: All raw pointers come from NonNull<Node<T, N>> captured during
        // traversal.  They originate from heap allocations owned by this SkipList.
        // No safe references to any node exist while this block runs.
        let new_tail_ptr: *mut Node<T, N> = unsafe {
            // `current` is the node at rank len (the new tail).
            let new_tail_ptr: *mut Node<T, N> = new_tail_node.as_ptr();

            let new_tail_height = (*new_tail_ptr).level();

            // Clear the new tail's own forward skip links: they point to
            // nodes that are about to be freed.
            for link in (*new_tail_ptr).links_mut() {
                *link = None;
            }

            // For levels at or above the new tail's height, the predecessor at
            // each such level may have a skip link that spans past the cut;
            // clear it.
            for l in new_tail_height..max_levels {
                (*precursors[l].as_ptr()).links_mut()[l] = None;
            }

            (*new_tail_ptr).truncate_next();

            new_tail_ptr
        };

        // SAFETY: new_tail_ptr is a live, heap-allocated node owned by this
        // SkipList; it will not be freed until the list itself is dropped.
        self.tail = Some(unsafe { NonNull::new_unchecked(new_tail_ptr) });
        self.len = len;
    }

    /// Splits the list at the given index, returning a new list containing
    /// all elements from index `at` onward.
    ///
    /// After the call, `self` contains elements at indices `[0, at)` and the
    /// returned list contains elements previously at indices `[at, len)`,
    /// renumbered from 0 in the returned list.
    ///
    /// Navigation to the split point is `$O(\log n)$`. Both halves are left in a
    /// consistent state after the call.
    ///
    /// # Panics
    ///
    /// Panics if `at > self.len()`.
    ///
    /// # Examples
    ///
               
                                          
       
                                           
                        
                           
         
       
                               
                                                           
                                                           
                                      
                                   
           
    #[expect(
        clippy::expect_used,
        reason = "`take_next_chain` returns None only if there is no successor, \
                  which cannot happen when at < self.len (validated above); \
                  Link::new(dist) succeeds because dist >= 1 by construction"
    )]
    #[expect(
        clippy::multiple_unsafe_ops_per_block,
        reason = "take_next_chain, set_head_next, NonNull::new_unchecked, and \
                  rebuild_skip_links all touch provably disjoint heap nodes; \
                  splitting across blocks would require unsafe-crossing raw-pointer \
                  variables"
    )]
    #[inline]
    #[must_use]
    pub fn split_off(&mut self, at: usize) -> Self
    where
        G: Clone,
    {
        assert!(
            at <= self.len,
            "split_off index {at} is out of bounds (len = {})",
            self.len
        );

        let tail_len = self.len.saturating_sub(at);
        let max_levels = self.head_ref().level();

        // Edge case: nothing to split off, return an empty list.
        if tail_len == 0 {
            // SAFETY: `Box::into_raw` transfers ownership; freed in `Drop`.
            let head =
                unsafe { NonNull::new_unchecked(Box::into_raw(Box::new(Node::new(max_levels)))) };
            return Self {
                head,
                tail: None,
                len: 0,
                generator: self.generator.clone(),
            };
        }

        // Edge case: split at position 0, transfer everything to the result.
        if at == 0 {
            let old_len = self.len;
            // SAFETY: `Box::into_raw` transfers ownership; freed in `Drop`.
            let result_head =
                unsafe { NonNull::new_unchecked(Box::into_raw(Box::new(Node::new(max_levels)))) };
            let mut result = Self {
                head: result_head,
                tail: None, // set by rebuild below
                len: old_len,
                generator: self.generator.clone(),
            };

            // Transfer the entire node chain from self.head to result.head.
            // SAFETY: We hold &mut self; no other references to any node
            // exist.  take_next_chain detaches cleanly.  set_head_next
            // wires the first node to result.head.
            unsafe {
                let head_ptr: *mut Node<T, N> = self.head.as_ptr();
                if let Some(first_nn) = (*head_ptr).take_next_chain() {
                    (*result.head.as_ptr()).set_head_next(first_nn);
                }
            }

            for link in self.head_mut().links_mut() {
                *link = None;
            }
            self.tail = None;
            self.len = 0;

            // Rebuild result's skip links (result.head is new; data nodes'
            // inter-node links are stale for the new head).
            // SAFETY: result.head is exclusively owned; all nodes reachable
            // via result.head.next are live heap allocations.
            unsafe {
                result.tail = Node::rebuild(result.head);
            }

            return result;
        }

        // General case: 0 < at < self.len.
        //
        // Navigate to the pivot (node[at - 1], the last node to keep in
        // self), detach the tail chain, wire it to a fresh head, then
        // rebuild skip links for both halves.
        //
        // SAFETY: at > 0 and at < self.len, so node_ptr_at(at - 1) returns
        // a valid data node.  We hold &mut self, so exclusive access is
        // guaranteed throughout.
        unsafe {
            let pivot: *mut Node<T, N> = self.node_ptr_at(at.saturating_sub(1)).as_ptr();

            // Detach nodes [at ..] from the pivot.  Guaranteed to succeed
            // because at < self.len means the pivot has at least one
            // successor.
            let first_of_tail = (*pivot)
                .take_next_chain()
                .expect("pivot has a successor because at < self.len");

            // Build the returned list.
            // SAFETY: `Box::into_raw` transfers ownership; freed in `Drop`.
            let result_head =
                NonNull::new_unchecked(Box::into_raw(Box::new(Node::new(max_levels))));
            let mut result = Self {
                head: result_head,
                tail: None, // set by rebuild below
                len: tail_len,
                generator: self.generator.clone(),
            };
            (*result.head.as_ptr()).set_head_next(first_of_tail);

            self.tail = Some(NonNull::new_unchecked(pivot));
            self.len = at;

            self.tail = Node::rebuild(self.head);
            result.tail = Node::rebuild(result.head);

            result
        }
    }

    /// Moves all elements from `other` to the end of `self`, leaving `other` empty.
    ///
    /// Elements are appended in the order they appear in `other`.
    ///
    /// When both lists share the same maximum level count (which is always the
    /// case for lists created with [`new`](SkipList::new) or
    /// [`with_capacity`](SkipList::with_capacity)), the operation runs in
    /// `$O(\log n)$` time. When the maximum level counts differ, the operation
    /// falls back to `$O(k \log(n+k))$` via repeated
    /// [`push_back`](SkipList::push_back) calls.
    ///
    /// # Examples
    ///
               
                                          
       
                                           
                       
                       
       
                                           
                       
                       
       
                         
                              
                                                                        
           
    #[expect(
        clippy::expect_used,
        clippy::missing_panics_doc,
        reason = "take_next_chain returns Some because other.is_empty() was checked above; \
                  Link::new distance = self_len + other_link.distance - pred_rank >= 1 always \
                  because other_link.distance >= 1 (NonZeroUsize) and pred_rank <= self_len"
    )]
    #[expect(
        clippy::indexing_slicing,
        reason = "l < max_levels = precursors.len() = head.links.len() = other_head.links.len(); \
                  l indexes both precursors[l] and links[][l] simultaneously"
    )]
    #[expect(
        clippy::multiple_unsafe_ops_per_block,
        reason = "chain detach, prev/next splice, and cross-seam link wiring all touch \
                  provably disjoint heap nodes; splitting across blocks would require \
                  unsafe-crossing raw-pointer variables"
    )]
    #[inline]
    pub fn append(&mut self, other: &mut Self) {
        if other.is_empty() {
            return;
        }

        let self_len = self.len;
        let other_len = other.len;
        let max_levels = self.head_ref().level();

        // Slow path: different level-generator sizes, fall back to re-insertion
        // to avoid out-of-bounds indexing in the fast-path link wiring below.
        if max_levels != other.head_ref().level() {
            while let Some(val) = other.pop_front() {
                self.push_back(val);
            }
            return;
        }

        // Fast path: splice chains and rewrite only the cross-seam skip links.
        //
        // IndexMutVisitor with target = self_len + 1 advances to the end of self,
        // recording the rightmost predecessor at each level.
        // into_parts() releases the &mut borrow on self.head.
        let (_, precursors, precursor_distances) = {
            let mut visitor = IndexMutVisitor::new(self.head, self_len.saturating_add(1));
            visitor.traverse();
            visitor.into_parts()
        };

        // SAFETY: We hold `&mut self` and `&mut other`, giving exclusive access to
        // every node in both lists.  `other_head_ptr` is derived from `other`'s
        // disjoint `Box<Node<T>>` allocation.  Within the block each node field is
        // accessed at most once, so no simultaneous aliasing occurs.
        unsafe {
            let head_ptr: *mut Node<T, N> = self.head.as_ptr();
            let other_head_ptr: *mut Node<T, N> = other.head.as_ptr();

            // Step 1: detach other's node chain from other's sentinel head.
            let first_nn = (*other_head_ptr)
                .take_next_chain()
                .expect("other is non-empty");

            // Step 2: splice other's chain onto the end of self's chain.
            // If self is non-empty, attach after self.tail; otherwise attach
            // directly after self's sentinel head.
            if let Some(tail_nn) = self.tail {
                (*tail_nn.as_ptr()).set_head_next(first_nn);
            } else {
                (*head_ptr).set_head_next(first_nn);
            }

            // Step 3: wire the cross-seam skip links.
            //
            // For each level l, if other's head had a link at level l pointing
            // into other's chain, compute a new distance for the corresponding
            // predecessor in self:
            //
            //   distance = (self_len + other_link.distance) - pred_rank
            //
            // distance >= 1 because other_link.distance >= 1 (NonZeroUsize) and
            // pred_rank <= self_len.
            for l in 0..max_levels {
                if let Some(other_link) = (*other_head_ptr).links()[l].as_ref() {
                    let pred_ptr = precursors[l].as_ptr();
                    let pred_rank = precursor_distances[l];
                    let distance = self_len
                        .saturating_add(other_link.distance().get())
                        .saturating_sub(pred_rank);
                    (*pred_ptr).links_mut()[l] = Some(
                        Link::new(other_link.node(), distance)
                            .expect("distance >= 1 by construction"),
                    );
                }
            }

            let new_tail = other.tail;
            for link in (*other_head_ptr).links_mut() {
                *link = None;
            }
            other.tail = None;
            other.len = 0;

            self.len = self_len.saturating_add(other_len);
            self.tail = new_tail;
        }
    }
}

            
           
                                     

                               

                  

           
                           
                                              
                     
                                 
                                  
                                       
                                      
     

           
                               
                                              
                           
                     
                                 
                                  
                                       
                                      
     

           
                                  
                                              
                         
                              
         
                     
                                 
                                  
                                       
                                      
                                                         
     

           
                                   
                                                           
                                              
                        
                              
         
                     
                           
                           
                                  
                                           
                                           
     

           
                                 
                                              
                          
                     
                                                           
                                 
     

           
                           
                                                          
                            
                                                
                       
                              
         
                     
                                  
                                 
     

                     

           
                                                
                                                         
                          
                          
                          
                         
                                  
                                           
                                          
     

           
                                         
                                                         
                          
                          
                         
                                  
     

           
                                       
                                                         
                          
                          
                          
                         
                                 
                                  
                                       
                                      
     

           
                          
                                                         
                          
                          
                          
                         
                                  
                                           
                                          
                
                           
                              
                                              
                          
          
     

           
                                          
                                                         
                        
                                                 
         
                                      
                                  
                                          
                                          
                                          
                                      
     

           
                                        
                                              
                        
                              
         
                         
                                          
     

           
                                   
                                              
                        
                              
         
                         
                                           
     

           
                              
                                              
                         
                                 
                         
                                 
     

           
                                         
                                                         
                        
                              
         
                                   
                                         
                                  
                                          
                                          
                                           
                                           
     

           
                                      
                                              
                         
                              
         
                                    
                                    
                                  
                                          
                                          
                                          
                                          
                                          
     

           
                              
                               
                                
                                                
                       
                              
         
                                              
                                     
                          
                                              
         
                                                   
     

                      

           
                               
                                           
                               
                              
                              
     

           
                                         
                                           
                        
                           
         
                               
                               
                              
                                                           
                                            
     

           
                                          
                                           
                        
                           
         
                               
                              
                               
                                                           
                                            
     

           
                           
                                           
                        
                           
         
                               
                                                           
                                                           
                                      
                                   
     

           
                                
                                           
                        
                           
         
                               
                               
                               
     

           
                                       
                                           
                        
                           
         
                               
                                        
                                       
                                        
                                       
     

           
             
                               
                                         
                                   
                                                                        
      
                                    
                                           
                        
                           
         
                               
                       
                                                    
         
                       
                                                          
         
     

           
                                           
                                           
                        
                               
                              
                               
                                        
     

           
                                          
                                           
                        
                               
                               
                                        
                              
     

           
                              
                                           
                        
                           
         
                                   
                        
                         
                                                           
                                                           
                                       
                                        
     

           
                                               
                                         
                                           
                        
                           
         
                             
     

           
                               
                           
                                             
                       
                           
         
                 
                                     
                                                    
                                                                                                 
          
                       
                                
                                
                                    
                                                                 
                        
                                           
         
                              
                                                  
         
     

                   

           
                            
                                           
                                           
                         
                              
                              
     

           
                             
                                           
                        
                           
         
                                           
                         
                               
                              
                                                         
                                    
     

           
                            
                                           
                                           
                        
                           
         
                         
                               
                              
                                                         
                                    
     

           
                       
                                           
                       
                       
                                           
                       
                       
                         
                              
                                                         
                                       
     

           
                             
                                           
                       
                           
         
                                           
                       
                           
         
                         
                               
                               
     

           
                                    
                                           
                        
                           
         
                                           
                        
                           
         
                         
                                        
                                       
     

           
                           
                                           
                        
                           
         
                                           
                        
                           
         
                         
                        
                         
                                                           
                                             
                                                           
                                  
     

           
                           
                        
                        
                                             
                       
                           
         
                                             
                             
                           
         
                         
                                   
                             
                                           
         
     

           
                            
                           
                           
                                             
                       
                           
         
                                             
                             
                           
         
                         
                                   
                              
                                                                 
                             
                                           
         
                                  
                                                           
                                                          
                                   
     

                           

           
                                               
                                   

                                                         

                                                      
                                                                   
                         
                              
         

                        
                                                     
                                        
                                      
                                                                                
                                                                                
                                                                                
                                                                                
                                                                                

                        
                           
                           
                           
                           
                           
                           
                           
                           
                           
                            
               
         
              
     
 
