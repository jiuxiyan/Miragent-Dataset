//! Insertion and removal operations for [`SkipMap`](super::SkipMap).

use core::ptr::NonNull;

use super::SkipMap;
use crate::{
    comparator::{Comparator, ComparatorKey},
    level_generator::LevelGenerator,
    node::{
        Node,
        link::Link,
        visitor::{OrdIndexMutVisitor, OrdMutVisitor, Visitor},
    },
};

impl<K, V, const N: usize, C: Comparator<K>, G: LevelGenerator> SkipMap<K, V, N, C, G> {
    /// Inserts a key-value pair into the map.
    ///
    /// If the map already contained an entry with this key, the value is
    /// updated in place and the old value is returned as `Some(old_value)`.
    /// Otherwise, the entry is inserted at its sorted position and `None`
    /// is returned.
    ///
    /// When duplicate keys are present the first matching entry (in sorted
    /// order) is the one that is updated.
    ///
    /// This operation is `$O(\log n)$` on average.
    ///
    /// # Examples
    ///
               
                                        
       
                                                  
                                             
                                             
                                                  
                                 
                                            
           
    #[expect(
        clippy::expect_used,
        clippy::missing_panics_doc,
        clippy::unwrap_in_result,
        reason = "Link::new distances are computed to be >= 1; \
                  increment_distance overflow requires > usize::MAX nodes; \
                  precursors[0] always exists because max_levels >= 1; \
                  value_mut on a data node always returns Some; \
                  all expects fire only on internal invariant violations, not on user input"
    )]
    #[expect(
        clippy::indexing_slicing,
        reason = "precursors[0] is valid: max_levels >= 1 so precursors.len() >= 1; \
                  precursors[l].links_mut()[l] is valid: OrdIndexMutVisitor guarantees \
                  each precursor node has a link slot at the level it was recorded for; \
                  new_raw.links_mut()[l] is valid: l < height <= new_raw.level()"
    )]
    #[expect(
        clippy::multiple_unsafe_ops_per_block,
        reason = "insertion and link wiring touch provably disjoint heap nodes; \
                  splitting across blocks would require unsafe-crossing raw-pointer variables"
    )]
    #[inline]
    pub fn insert(&mut self, key: K, value: V) -> Option<V> {
        // height ∈ [0, total]: number of skip links to allocate.
        let height = self.generator.level();

        // `self.head` is a `NonNull` (a `Copy` type), so copying it does not
        // borrow `self`.  The closure borrows only `self.comparator` (shared),
        // which is a distinct field from `self.head`.  Both borrows coexist
        // safely and are released when `visitor` is dropped via `into_parts()`.
        let (current_rank, current, found, precursors, precursor_distances) = {
            let head = self.head;
            let cmp = |entry: &(K, V), k: &K| self.comparator.compare(&entry.0, k);
            let mut visitor = OrdIndexMutVisitor::new(head, &key, cmp);
            visitor.traverse();
            let rank = visitor.current_rank_internal();
            let (current, found, precursors, precursor_distances) = visitor.into_parts();
            (rank, current, found, precursors, precursor_distances)
        };
        // `visitor` and `cmp` are dropped here, releasing the borrow on
        // `self.comparator`.  `key` is no longer borrowed by the visitor.

        if found {
            // The key already exists at `current`.  Swap the value in place;
            // no structural change means skip links remain valid.
            //
            // SAFETY: `found` is true, so `current` is a live data node owned
            // by this SkipMap.  No other &mut reference to it exists while we
            // hold `&mut self`.
            let old = unsafe {
                let pair = current
                    .as_ptr()
                    .as_mut()
                    .expect("non-null")
                    .value_mut()
                    .expect("data node has value");
                core::mem::replace(&mut pair.1, value)
            };
            return Some(old);
        }

        // `found == false`: current is the last node with key < `key`.
        // new_rank = current_rank + 1.
        let new_rank = current_rank.saturating_add(1);

        // SAFETY: All raw pointers originate from `NonNull<Node<(K,V), N>>`
        // values captured during traversal.  They point into heap allocations
        // exclusively owned by this `SkipMap`.  No safe `&mut` references to
        // any node exist while this block runs.  The pointer `new_raw` is
        // distinct from every precursor: it is freshly allocated by
        // `Node::insert_after`.
        let new_node_nonnull: NonNull<Node<(K, V), N>> = unsafe {
            // `found == false`: current is the last node strictly less than key;
            // insert the new node immediately after it.
            let new_raw: *mut Node<(K, V), N> =
                Node::insert_after(current, Node::with_value(height, (key, value))).as_ptr();

            // Wire skip links with accurate distances.
            //
            // For l < height (new node's tower reaches this level):
            //   Before: pred (rank D) --[d]--> X (rank D + d)
            //   After:  pred (rank D) --[new_rank - D]--> new_node (rank new_rank)
            //           new_node      --[D + d + 1 - new_rank]--> X (rank D + d + 1)
            //
            // For l >= height (new node has no tower slot here):
            //   pred.links[l] still points to X (now at rank D + d + 1);
            //   increment its distance by 1.
            for (l, (pred_nn, pred_rank)) in precursors
                .iter()
                .copied()
                .zip(precursor_distances.iter().copied())
                .enumerate()
            {
                let pred_ptr = pred_nn.as_ptr();
                if l < height {
                    let distance = new_rank.saturating_sub(pred_rank);
                    let old_link = (*pred_ptr).links_mut()[l].take();
                    (*pred_ptr).links_mut()[l] = Some(
                        Link::new(NonNull::new_unchecked(new_raw), distance)
                            .expect("distance >= 1"),
                    );
                    (*new_raw).links_mut()[l] = if let Some(old) = old_link {
                        let new_d = old
                            .distance()
                            .get()
                            .saturating_sub(distance)
                            .saturating_add(1);
                        Some(Link::new(old.node(), new_d).expect("new_d >= 1"))
                    } else {
                        None
                    };
                } else if let Some(link) = (*pred_ptr).links_mut()[l].as_mut() {
                    link.increment_distance()
                        .expect("distance overflow requires > usize::MAX nodes");
                }
            }

            NonNull::new_unchecked(new_raw)
        };

        // The new node is the tail if it has no successor.
        // SAFETY: `new_node_nonnull` was just created from `Box::into_raw`
        // above; it is properly aligned, fully initialized, and no other
        // reference to it exists yet.
        let is_new_tail = unsafe { new_node_nonnull.as_ref() }.next().is_none();
        if is_new_tail {
            self.tail = Some(new_node_nonnull);
        }

        self.len = self.len.saturating_add(1);
        None
    }

    /// Removes the entry with the given key and returns its value, or `None`
    /// if the key is absent.
    ///
    /// When duplicate keys are present the first matching entry (in sorted
    /// order) is removed.
    ///
    /// This operation is O(log n) on average.
    ///
    /// # Examples
    ///
               
                                        
       
                                                  
                           
                           
                                              
                                         
                                 
           
    #[inline]
    pub fn remove<Q>(&mut self, key: &Q) -> Option<V>
    where
        Q: ?Sized,
        C: ComparatorKey<K, Q>,
    {
        self.remove_impl_q(key).map(|(_, v)| v)
    }

    /// Removes the entry with the given key and returns the key-value pair,
    /// or `None` if the key is absent.
    ///
    /// When duplicate keys are present the first matching entry (in sorted
    /// order) is removed.
    ///
    /// This operation is `$O(\log n)$` on average.
    ///
    /// # Examples
    ///
               
                                        
       
                                                  
                               
                                                             
                                               
           
    #[inline]
    pub fn remove_entry<Q>(&mut self, key: &Q) -> Option<(K, V)>
    where
        Q: ?Sized,
        C: ComparatorKey<K, Q>,
    {
        self.remove_impl_q(key)
    }

    /// Non-generic removal used internally (e.g. by `merge`) where the key
    /// type is always `K`.  Avoids requiring `C: ComparatorKey<K, K>` on
    /// callers that only ever pass `&K`.
    #[expect(
        clippy::expect_used,
        reason = "Link::new distance is pred_to_target + target_to_succ - 1 >= 1; \
                  decrement_distance panics only on underflow to 0 which cannot happen \
                  for valid skip-link distances; all expects are invariant violations"
    )]
    #[expect(
        clippy::indexing_slicing,
        reason = "l iterates 0..max_levels; precursors[l] is valid because \
                  OrdMutVisitor fills all max_levels entries; \
                  links_mut()[l] is valid because l < node.level() = max_levels"
    )]
    #[expect(
        clippy::multiple_unsafe_ops_per_block,
        reason = "link splicing and node pop touch provably disjoint heap nodes; \
                  splitting across blocks would require unsafe-crossing raw-pointer variables"
    )]
    #[inline]
    pub(super) fn remove_impl(&mut self, key: &K) -> Option<(K, V)> {
        let (target_ptr, found, precursors) = {
            let head = self.head;
            let cmp = |entry: &(K, V), k: &K| self.comparator.compare(&entry.0, k);
            let mut visitor = OrdMutVisitor::new(head, key, cmp);
            visitor.traverse();
            visitor.into_parts()
        };

        if !found {
            return None;
        }

        let max_levels = self.head_ref().level();

        // SAFETY: `found` is true, so `target_ptr` is a live data node owned
        // by this SkipMap.  `precursors[l]` for l < target_height have their
        // level-l link pointing to `target_ptr` (skip-list invariant +
        // OrdMutVisitor semantics for Equal).  For l >= target_height,
        // `precursors[l]` is the last node at level l whose link spans past
        // `target_ptr`.  No other &mut references to any node exist.
        let (kv, new_tail) = unsafe {
            let target_height = target_ptr.as_ref().level();
            let target_raw = target_ptr.as_ptr();

            // Splice out target_ptr with accurate distance maintenance.
            //
            // For l < target_height: pred.links[l] points to target (dist d1),
            //   target.links[l] points to succ (dist d2) or None.
            //   New: pred.links[l] points to succ (dist d1 + d2 - 1) or None.
            // For l >= target_height: pred.links[l] spans over target to some
            //   node at a rank 1 higher than before; decrement the distance.
            for (l, pred_nn) in precursors.iter().enumerate().take(max_levels) {
                let pred_ptr = pred_nn.as_ptr();
                if l < target_height {
                    let old_link = (*pred_ptr).links_mut()[l].take();
                    let target_link = (*target_raw).links_mut()[l].take();
                    (*pred_ptr).links_mut()[l] = match (old_link, target_link) {
                        (Some(pred_to_target), Some(target_to_succ)) => {
                            let new_dist = pred_to_target
                                .distance()
                                .get()
                                .saturating_add(target_to_succ.distance().get())
                                .saturating_sub(1);
                            Some(Link::new(target_to_succ.node(), new_dist).expect("new_dist >= 1"))
                        }
                        (_, None) => None,
                        (None, tgt) => tgt,
                    };
                } else if let Some(link) = (*pred_ptr).links_mut()[l].as_mut() {
                    link.decrement_distance()
                        .expect("skip link spanning target has distance >= 2");
                }
            }

            // Capture predecessor before removing the node.
            let new_tail = (*target_raw).prev();
            let mut popped = (*target_raw).pop();
            (popped.take_value(), new_tail)
        };

        if self.tail == Some(target_ptr) {
            self.tail = if self.len == 1 { None } else { new_tail };
        }
        self.len = self.len.saturating_sub(1);
        kv
    }

    /// Generic removal for the public `remove` / `remove_entry` API.
    ///
    /// Accepts any borrowed form `Q` of `K` via [`ComparatorKey`].
    #[expect(
        clippy::expect_used,
        reason = "Link::new distance is pred_to_target + target_to_succ - 1 >= 1; \
                  decrement_distance panics only on underflow to 0 which cannot happen \
                  for valid skip-link distances; all expects are invariant violations"
    )]
    #[expect(
        clippy::indexing_slicing,
        reason = "l iterates 0..max_levels; precursors[l] is valid because \
                  OrdMutVisitor fills all max_levels entries; \
                  links_mut()[l] is valid because l < node.level() = max_levels"
    )]
    #[expect(
        clippy::multiple_unsafe_ops_per_block,
        reason = "link splicing and node pop touch provably disjoint heap nodes; \
                  splitting across blocks would require unsafe-crossing raw-pointer variables"
    )]
    #[inline]
    fn remove_impl_q<Q>(&mut self, key: &Q) -> Option<(K, V)>
    where
        Q: ?Sized,
        C: ComparatorKey<K, Q>,
    {
        let (target_ptr, found, precursors) = {
            let head = self.head;
            let cmp = |entry: &(K, V), q: &Q| self.comparator.compare_key(&entry.0, q);
            let mut visitor = OrdMutVisitor::new(head, key, cmp);
            visitor.traverse();
            visitor.into_parts()
        };

        if !found {
            return None;
        }

        let max_levels = self.head_ref().level();

        // SAFETY: same as `remove_impl`.
        let (kv, new_tail) = unsafe {
            let target_height = target_ptr.as_ref().level();
            let target_raw = target_ptr.as_ptr();

            for (l, pred_nn) in precursors.iter().enumerate().take(max_levels) {
                let pred_ptr = pred_nn.as_ptr();
                if l < target_height {
                    let old_link = (*pred_ptr).links_mut()[l].take();
                    let target_link = (*target_raw).links_mut()[l].take();
                    (*pred_ptr).links_mut()[l] = match (old_link, target_link) {
                        (Some(pred_to_target), Some(target_to_succ)) => {
                            let new_dist = pred_to_target
                                .distance()
                                .get()
                                .saturating_add(target_to_succ.distance().get())
                                .saturating_sub(1);
                            Some(Link::new(target_to_succ.node(), new_dist).expect("new_dist >= 1"))
                        }
                        (_, None) => None,
                        (None, tgt) => tgt,
                    };
                } else if let Some(link) = (*pred_ptr).links_mut()[l].as_mut() {
                    link.decrement_distance()
                        .expect("skip link spanning target has distance >= 2");
                }
            }

            // Capture predecessor before removing the node.
            let new_tail = (*target_raw).prev();
            let mut popped = (*target_raw).pop();
            (popped.take_value(), new_tail)
        };

        if self.tail == Some(target_ptr) {
            self.tail = if self.len == 1 { None } else { new_tail };
        }
        self.len = self.len.saturating_sub(1);
        kv
    }

    /// Removes and returns the minimum-key entry, or `None` if the map is
    /// empty.
    ///
    /// This operation is `$O(\log n)$` on average.
    ///
    /// # Examples
    ///
               
                                        
       
                                                  
                           
                           
                                                    
                                                    
                                          
           
    #[expect(
        clippy::expect_used,
        clippy::missing_panics_doc,
        clippy::unwrap_in_result,
        reason = "head.next is Some because is_empty() was checked first; \
                  decrement_distance panics only if a distance would underflow to 0, which \
                  cannot happen because every skip link spanning front has distance >= 2; \
                  all expects fire only on internal invariant violations, not user input"
    )]
    #[expect(
        clippy::indexing_slicing,
        reason = "l is bounded by front_height <= max_levels, which equals the length \
                  of the links slice on every node, so all accesses are in bounds"
    )]
    #[expect(
        clippy::multiple_unsafe_ops_per_block,
        reason = "link unwiring, pointer extraction, and node pop all touch provably \
                  disjoint heap nodes; splitting across blocks would require \
                  unsafe-crossing raw-pointer variables"
    )]
    #[inline]
    pub fn pop_first(&mut self) -> Option<(K, V)> {
        if self.is_empty() {
            return None;
        }

        let max_levels = self.head_ref().level();

        // SAFETY: All raw pointers originate from heap allocations owned by
        // this SkipMap.  No safe &mut references to any node exist while this
        // block runs.  head_ptr and front_ptr are distinct heap allocations;
        // all slice accesses are bounded by front_height <= max_levels =
        // links.len().
        let kv = unsafe {
            let head_ptr: *mut Node<(K, V), N> = self.head.as_ptr();

            // front_ptr is the node at rank 1.  The list is non-empty, so
            // head.next is Some.  Converting the &mut to NonNull releases the
            // borrow immediately, leaving no live &mut when we later use
            // head_ptr.
            let front_ptr: *mut Node<(K, V), N> =
                NonNull::from((*head_ptr).next_as_mut().expect("list is non-empty")).as_ptr();

            let front_height = (*front_ptr).level();

            // Splice out front_node: move its skip links back to head.
            //
            // For l < front_height: head.links[l] pointed to front_node with
            //   distance 1 (front is always adjacent to head).  The new
            //   distance is 1 + front.links[l].distance - 1 =
            //   front.links[l].distance.  So copying front_node.links[l]
            //   directly is correct.
            // For l >= front_height: head.links[l] skips over front_node to a
            //   node at rank r.  After removing front, that node is now at
            //   rank r - 1, so the distance decreases by 1.
            for l in 0..front_height {
                (*head_ptr).links_mut()[l] = (*front_ptr).links_mut()[l].take();
            }
            for l in front_height..max_levels {
                if let Some(link) = (*head_ptr).links_mut()[l].as_mut() {
                    link.decrement_distance()
                        .expect("skip link spanning front node has distance >= 2");
                }
            }

            let mut popped = (*front_ptr).pop();
            popped.take_value()
        };

        self.len = self.len.saturating_sub(1);
        if self.len == 0 {
            self.tail = None;
        }
        kv
    }

    /// Removes and returns the maximum-key entry, or `None` if the map is
    /// empty.
    ///
    /// This operation is `$O(\log n)$` on average.
    ///
    /// # Examples
    ///
               
                                        
       
                                                  
                           
                           
                                                   
                                                   
                                         
           
    #[expect(
        clippy::expect_used,
        clippy::missing_panics_doc,
        clippy::unwrap_in_result,
        reason = "self.tail is Some because is_empty() was checked first; \
                  all expects fire only on internal invariant violations, not user input"
    )]
    #[expect(
        clippy::indexing_slicing,
        reason = "l is bounded by tail_height <= max_levels, which equals the length \
                  of the links slice on every node, so all accesses are in bounds"
    )]
    #[expect(
        clippy::multiple_unsafe_ops_per_block,
        reason = "link clearing and node pop touch provably disjoint heap nodes; \
                  splitting across blocks would require unsafe-crossing raw-pointer variables"
    )]
    #[inline]
    pub fn pop_last(&mut self) -> Option<(K, V)> {
        if self.is_empty() {
            return None;
        }

        let tail_ptr: NonNull<Node<(K, V), N>> = self.tail.expect("non-empty map has a tail");

        // SAFETY: tail_ptr is a live, valid data node for the lifetime of
        // &mut self.  No other &mut reference to it exists.
        let tail_height = unsafe { tail_ptr.as_ref() }.level();

        // Find the predecessor of the tail at each skip level using a
        // pointer-equality forward traversal.
        //
        // At each level l < tail_height, advance from `current` while the
        // level-l link does NOT point to the tail.  When the loop stops,
        // `current` is the unique predecessor at level l (the node whose
        // link[l] == tail).  `current` is not reset between levels: the
        // skip-list structure guarantees we can only advance forward.
        //
        // For levels l >= tail_height, no node can link directly to the tail
        // (tail has no tower slot at those levels), so no links need clearing.
        let precursors: [NonNull<Node<(K, V), N>>; N] = {
            let mut arr = [self.head; N];
            let mut current = self.head;

            for l in (0..tail_height).rev() {
                loop {
                    // SAFETY: `current` is a valid node in this list, live for
                    // the duration of &mut self.  No exclusive reference exists.
                    let maybe_link = unsafe { current.as_ref() }
                        .links()
                        .get(l)
                        .and_then(|lk| lk.as_ref());
                    match maybe_link {
                        None => break,
                        Some(link) if link.node() == tail_ptr => break,
                        Some(link) => current = link.node(),
                    }
                }
                arr[l] = current;
            }
            arr
        };

        // SAFETY: All raw pointers come from NonNull<Node<(K,V), N>> values
        // captured during traversal or from self.tail.  No safe &mut
        // references to any node exist while this block runs.
        let (kv, new_tail) = unsafe {
            let tail_raw = tail_ptr.as_ptr();

            // Clear all skip links pointing to the tail.
            // For levels >= tail_height no link points to the tail: no-op.
            for (l, pred_nn) in precursors.iter().enumerate().take(tail_height) {
                (*pred_nn.as_ptr()).links_mut()[l] = None;
            }

            // Capture predecessor before removing the node.
            let new_tail = (*tail_raw).prev();
            let mut popped = (*tail_raw).pop();
            (popped.take_value(), new_tail)
        };

        self.tail = if self.len == 1 { None } else { new_tail };
        self.len = self.len.saturating_sub(1);
        kv
    }
}

            
           
                                     

                              
                                        

                   

           
                                         
                                                  
                                             
                                 
                                 
     

           
                                                 
                                                  
                           
                                     
                                   
                                 
                                            
     

           
                                                      
                                                 
                          
                          
                          
                                 
                                                           
                                                          
     

           
                              
                                                 
                         
                                                         
                         
                                                         
                         
                                                  
                                                         
     

           
                                                     
                                                  
                            
                                                             
                                                            
     

           
                                         
                                                     
                               
                                                    
         
                                   
                               
                                                     
         
     

           
                                                 
                                                      
                                                
                                                                                
                           
                           
                           
                                                                            
                                                            
                                                           
     

                                  

           
                                         
                                                  
                                          
     

           
                              
                                                  
                           
                                              
                                
                                                
                                               
     

           
                               
                                                 
                          
                          
                          
                                             
                                 
                                                           
     

           
                                   
                                                 
                          
                          
                          
                                             
                                 
                                                          
     

           
                                
                                                 
                          
                          
                          
                                             
                                 
                                      
                                                           
                                                          
     

           
                                             
                                                  
                               
                                                             
                                
     

           
                                           
                                                  
                                               
     

           
                                            
                                                 
                          
                       
                                       
     

                      

           
                                       
                                                 
                                          
     

           
                                               
                                                 
                          
                                                   
                                
     

           
                                                 
                                                 
                          
                          
                          
                                                   
                                                   
                                                   
                                          
     

           
                                            
                                                 
                          
                          
                          
                        
                                                           
     

                     

           
                                      
                                                 
                                         
     

           
                                              
                                                 
                          
                                                  
                                
     

           
                                                
                                                 
                          
                          
                          
                                                  
                                                  
                                                  
                                         
     

           
                                          
                                                 
                          
                          
                          
                       
                                                          
     

                                          

           
                                                  
                                                 
                            
                                  
         
                                  
                           
                           
         
                                 
     

           
                                            
                                                 
                         
                         
                         
                        
                                                          
                       
                                                         
     

           
                                            
                                                  
                              
                                 
                        
                                       
                                                  
     

           
                               
                                                 
                          
                          
                                                    
                                           
                                           
     

                               

           
                                   
                                                           
                                          
                                          
                                                 
                                            
                                                
     

           
                                         
                                                           
                                          
                                          
                                                                             
                                            
                                                      
     
 
