//! Value-based read access for [`OrderedSkipList`](super::OrderedSkipList).

use core::{cmp::Ordering, ops::Index};

use crate::{
    comparator::{Comparator, ComparatorKey},
    level_generator::LevelGenerator,
    node::visitor::{IndexVisitor, OrdIndexVisitor, OrdVisitor, Visitor},
    ordered_skip_list::OrderedSkipList,
};

impl<T, C: Comparator<T>, G: LevelGenerator, const N: usize> OrderedSkipList<T, N, C, G> {
    /// Returns a shared reference to the comparator used by this list.
    ///
    /// # Examples
    ///
               
                                                         
                                                
       
                                                 
                                                     
           
    #[inline]
    #[must_use]
    pub fn comparator(&self) -> &C {
        &self.comparator
    }

    /// Returns a shared reference to the first (smallest) element, or `None`
    /// if the list is empty.
    ///
    /// This operation is `$O(1)$`.
    ///
    /// # Examples
    ///
               
                                                         
       
                                                     
                                       
                       
                       
                       
                                           
           
    #[inline]
    #[must_use]
    pub fn first(&self) -> Option<&T> {
        self.head_ref().next_as_ref()?.value()
    }

    /// Returns a shared reference to the last (largest) element, or `None`
    /// if the list is empty.
    ///
    /// This operation is `$O(1)$`.
    ///
    /// # Examples
    ///
               
                                                         
       
                                                     
                                      
                       
                       
                       
                                          
           
    #[inline]
    #[must_use]
    pub fn last(&self) -> Option<&T> {
        // SAFETY: self.tail is Some iff len > 0, an invariant maintained by all
        // mutating operations. The pointer remains valid for the lifetime of &self.
        unsafe { self.tail?.as_ref().value() }
    }

    /// Returns `true` if the list contains an element that compares equal to
    /// `value`.
    ///
    /// This operation is `$O(\log n)$` on average.
    ///
    /// # Examples
    ///
               
                                                         
       
                                                     
                       
                       
       
                                   
                                    
           
    #[inline]
    #[must_use]
    pub fn contains<Q>(&self, value: &Q) -> bool
    where
        Q: ?Sized,
        C: ComparatorKey<T, Q>,
    {
        let head = self.head_ref();
        let cmp = |v: &T, q: &Q| self.comparator.compare_key(v, q);
        OrdVisitor::new(head, value, cmp).traverse().is_some()
    }

    /// Returns a shared reference to an element that compares equal to
    /// `value`, or `None` if no such element is present.
    ///
    /// This is an alias for [`get_fast`](OrderedSkipList::get_fast).
    /// When duplicates exist this may return any one of the equal occurrences;
    /// use [`get_first`] or [`get_last`] when the specific occurrence matters.
    ///
    /// This operation is `$O(\log n)$` on average.
    ///
    /// [`get_first`]: OrderedSkipList::get_first
    /// [`get_last`]: OrderedSkipList::get_last
    ///
    /// # Examples
    ///
               
                                                         
       
                                                     
                       
                       
                       
       
                                           
                                       
           
    #[inline]
    #[must_use]
    pub fn get<Q>(&self, value: &Q) -> Option<&T>
    where
        Q: ?Sized,
        C: ComparatorKey<T, Q>,
    {
        self.get_fast(value)
    }

    /// Returns a shared reference to an element that compares equal to
    /// `value`, or `None` if no such element is present.
    ///
    /// When duplicates exist this may return any one of the equal occurrences;
    /// use [`get_first`] or [`get_last`] when the specific occurrence matters.
    ///
    /// This operation is `$O(\log n)$` on average.
    ///
    /// [`get_first`]: OrderedSkipList::get_first
    /// [`get_last`]: OrderedSkipList::get_last
    ///
    /// # Examples
    ///
               
                                                         
       
                                                     
                       
                       
                       
       
                                                
                                            
           
    #[inline]
    #[must_use]
    pub fn get_fast<Q>(&self, value: &Q) -> Option<&T>
    where
        Q: ?Sized,
        C: ComparatorKey<T, Q>,
    {
        let head = self.head_ref();
        let cmp = |v: &T, q: &Q| self.comparator.compare_key(v, q);
        OrdVisitor::new(head, value, cmp).traverse()?.value()
    }

    /// Returns a shared reference to the **first** (lowest-rank) element that
    /// compares equal to `value`, or `None` if no such element is present.
    ///
    /// When duplicates exist this always returns the occurrence at the lowest
    /// rank, consistent with [`rank`] and [`count`].
    ///
    /// This operation is `$O(\log n)$` on average.
    ///
    /// [`rank`]: OrderedSkipList::rank
    /// [`count`]: OrderedSkipList::count
    ///
    /// # Examples
    ///
               
                                                         
       
                                                     
                       
                       
                       
                       
       
                                                  
                                                 
                                           
           
    #[inline]
    #[must_use]
    pub fn get_first<Q>(&self, value: &Q) -> Option<&T>
    where
        Q: ?Sized,
        C: ComparatorKey<T, Q>,
    {
        let head = self.head_ref();
        let cmp = |v: &T, q: &Q| self.comparator.compare_key(v, q);
        // OrdIndexVisitor advances only on strict Less, guaranteeing that
        // traversal lands on the *first* occurrence when duplicates exist.
        let mut visitor = OrdIndexVisitor::new(head, value, cmp);
        visitor.traverse()?.value()
    }

    /// Returns a shared reference to the **last** (highest-rank) element that
    /// compares equal to `value`, or `None` if no such element is present.
    ///
    /// When duplicates exist this always returns the occurrence at the highest
    /// rank.
    ///
    /// This operation is `$O(\log n)$` on average.
    ///
    /// # Examples
    ///
               
                                                         
       
                                                     
                       
                       
                       
                       
       
                                                  
                                                
                                                                       
           
    #[inline]
    #[must_use]
    pub fn get_last<Q>(&self, value: &Q) -> Option<&T>
    where
        Q: ?Sized,
        C: ComparatorKey<T, Q>,
    {
        let head = self.head_ref();
        // Treat Equal as Less so that traversal advances through *all* equal
        // nodes. After exhaustion, current() is the last equal node (or a
        // node that compares Less if none exist).
        let cmp_past = |v: &T, q: &Q| match self.comparator.compare_key(v, q) {
            core::cmp::Ordering::Equal | core::cmp::Ordering::Less => core::cmp::Ordering::Less,
            core::cmp::Ordering::Greater => core::cmp::Ordering::Greater,
        };
        let mut visitor = OrdVisitor::new(head, value, cmp_past);
        visitor.traverse();
        let current = visitor.current();
        // Verify the last node visited actually equals the target (it would be
        // a Less node when no matching element exists at all).
        current
            .value()
            .filter(|v| self.comparator.compare_key(v, value) == core::cmp::Ordering::Equal)
    }

    /// Returns a shared reference to the element at the given 0-based `index`,
    /// or `None` if `index` is out of bounds.
    ///
    /// This operation is `$O(\log n)$` on average.
    ///
    /// # Examples
    ///
               
                                                         
       
                                                     
                       
                       
                       
       
                                                   
                                                   
                                                   
                                               
           
    #[inline]
    #[must_use]
    pub fn get_by_index(&self, index: usize) -> Option<&T> {
        if index >= self.len {
            return None;
        }
        IndexVisitor::new(self.head_ref(), index.saturating_add(1))
            .traverse()
            .and_then(|node| node.value())
    }

    /// Returns the 0-based index of the first element that compares equal to
    /// `value`, or `None` if no such element is present.
    ///
    /// When duplicates exist the index of the first occurrence is returned.
    ///
    /// This operation is `$O(\log n)$` on average.
    ///
    /// # Examples
    ///
               
                                                         
       
                                                     
                        
                        
                        
       
                                            
                                            
                                            
                                         
           
    #[inline]
    #[must_use]
    pub fn rank<Q>(&self, value: &Q) -> Option<usize>
    where
        Q: ?Sized,
        C: ComparatorKey<T, Q>,
    {
        if self.is_empty() {
            return None;
        }
        let head = self.head_ref();
        let cmp = |v: &T, q: &Q| self.comparator.compare_key(v, q);
        let mut visitor = OrdIndexVisitor::new(head, value, cmp);
        visitor.traverse();
        visitor.found().then(|| visitor.rank())
    }

    /// Returns the number of elements that compare equal to `value`.
    ///
    /// Returns `0` if no such element is present.
    ///
    /// This operation is `$O(\log n + k)$` where k is the count of equal elements.
    ///
    /// # Examples
    ///
               
                                                         
       
                                                     
                       
                       
                       
                       
       
                                      
                                      
                                       
           
    #[expect(
        clippy::expect_used,
        clippy::missing_panics_doc,
        reason = "found() being true guarantees traverse() returned Some; \
                  the expect fires only on an internal invariant violation"
    )]
    #[inline]
    #[must_use]
    pub fn count<Q>(&self, value: &Q) -> usize
    where
        Q: ?Sized,
        C: ComparatorKey<T, Q>,
    {
        if self.is_empty() {
            return 0;
        }
        // Use OrdIndexVisitor (Less-only advancement) to always land on the
        // *first* occurrence of `value`. OrdVisitor follows Equal skip links
        // which can skip earlier duplicates when multiple equal nodes exist.
        let head = self.head_ref();
        let cmp = |v: &T, q: &Q| self.comparator.compare_key(v, q);
        let mut visitor = OrdIndexVisitor::new(head, value, cmp);
        let first = visitor.traverse();
        if !visitor.found() {
            return 0;
        }
        let first_node = first.expect("found implies Some");
        let mut count = 1_usize;
        let mut cur = first_node.next_as_ref();
        while let Some(node) = cur {
            match node.value() {
                Some(v) if self.comparator.compare_key(v, value) == Ordering::Equal => {
                    count = count.saturating_add(1);
                    cur = node.next_as_ref();
                }
                _ => break,
            }
        }
        count
    }
}

// MARK: Index

impl<T, C: Comparator<T>, G: LevelGenerator, const N: usize> Index<usize>
    for OrderedSkipList<T, N, C, G>
{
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
        self.get_by_index(index).unwrap()
    }
}

            
           
                                     

                                      
                                                                                 

                     

           
                              
                                                 
                                    
     

           
                                          
                                                     
                       
                                   
     

           
                                              
                                                     
                       
                                    
     

           
                                                 
                                                     
                       
                                     
     

           
                                 
                                                     
                       
                       
                       
                                   
     

           
                                
                                                     
                       
                       
                       
                                   
     

           
                                  
                                                     
                       
                       
                       
                                   
     

           
                                           
                                                                  
                                                                          
                       
                       
                       
                                    
                                    
     

           
                                       
                                                     
                       
                        
                                    
     

           
                                     
                                                     
                       
                       
                                     
     

           
                             
                                                                  
                                                                          
                       
                       
                       
                                   
     

           
                                     
                                  
                                                   
                                                                                        
                       
                       
                       
                                   
                                    
     

                           

           
                         
                                                 
                                            
     

           
                         
                                                     
                       
                       
                       
                                                
     

           
                             
                                                     
                       
                       
                                            
     

           
                         
                                                     
                       
                       
                       
                                                
     

           
                        
                                                     
                       
                       
                       
                                                
     

           
                                                
                                                                  
                                                                          
                       
                       
                       
                       
                                                
     

           
                                     
                                  
                                                   
                                                                                        
                       
                       
                       
                                                
                                            
     

           
                                    
                                                     
                       
                       
                       
                               
                                                        
         
     

                      

           
                                
                                                 
                                             
     

           
                                    
                                                     
                       
                       
                                             
     

           
                                        
                                                     
                       
                       
                       
                                                 
     

           
                                                   
                                                                         
                                                     
                        
                           
         
                       
                       
                                                                         
                                       
                                    
                                                                              
                                                         
                                                         
     

           
                                            
                                                   
                                                                                        
                       
                       
                       
                                                 
                                             
     

                     

           
                               
                                                 
                                            
     

           
                                   
                                                     
                       
                       
                                            
     

           
                                       
                                                     
                       
                       
                       
                                                
     

           
                                                 
                                                                  
                                                                          
                       
                       
                       
                       
                       
                                                                                  
                                                                             
                                      
                                    
                                                        
     

           
                                   
                                                                  
                                                                          
                       
                       
                       
                                      
                                    
                                                             
     

           
                                           
                                                   
                                                                                        
                       
                       
                       
                                                
                                            
     

                         

           
                             
                                                 
                                               
     

           
                                 
                                                     
                            
                           
         
                                                   
                                                   
                                                   
     

           
                                     
                                                     
                       
                                               
                                                
     

           
                                      
                                                     
                        
                                                    
                                               
     

           
                                  
                                                       
                               
                           
         
                               
                                                       
         
                                                 
     

           
                                       
                                                                  
                                                                          
                       
                       
                       
                       
                                                   
                                                   
                                                   
                                                   
     

           
                                      
                                                     
                        
                           
         
                            
                                                   
                                                   
                                                   
                                                   
                                               
     

           
                                         
                                                   
                                                                                        
                       
                       
                       
                                                     
                                                   
                                                   
                                                   
     

                 

           
                     
                                                 
                                        
     

           
                         
                                                     
                       
                       
                                        
                                         
     

           
                              
                                                     
                        
                                            
     

           
                             
                                                     
                        
                        
                        
                                            
     

           
                            
                                                     
                        
                        
                        
                                            
     

           
                              
                                                     
                               
                           
         
                                           
                                           
                                           
                                           
     

           
                          
                                                       
                              
                           
         
                              
                                               
         
     

           
                                            
                                                                  
                                                                          
                       
                       
                       
                       
                                               
                                           
     

           
                                 
                                              
                                                   
                                                                                        
                       
                       
                       
                                           
                                           
                                           
     

                  

           
                      
                                                 
                                      
     

           
                            
                                                     
                       
                       
                                      
     

           
                                  
                                                     
                       
                       
                       
                                      
     

           
                                     
                                                                  
                                                                          
                       
                       
                       
                       
                       
                                      
     

           
                         
                                                                  
                                                                          
                       
                       
                       
                                      
     

           
                              
                                                     
                       
                       
                       
                                      
                                      
     

           
                                  
                                                   
                                                                                        
                       
                       
                       
                                      
                                      
                                       
     

                  

           
                      
                                                 
                                       
     

           
                               
                                                     
                        
                                            
     

           
                                  
                                                     
                       
                       
                       
                                           
     

           
                                  
                                                                           
                                  
                                                   
                                                                                        
                       
                       
                       
                                           
     

                 

           
                     
                                                 
                                      
     

           
                              
                                                     
                        
                                           
     

           
                                 
                                                     
                       
                       
                       
                                          
     

           
                                 
                                                                         
                                   
                                                   
                                                                                        
                       
                       
                       
                                          
     

                  

           
             
                                 
                                                                               
      
                          
                                                     
                            
                           
         
                               
                               
                               
     

           
             
                                 
                                                                                         
      
                                                     
                              
                                                     
                       
                    
     

           
             
                                 
                                                                         
      
                                                     
                                  
                                                 
                    
     

           
             
                                 
                                                                               
      
                               
                                                     
                        
                                
     

           
             
                                 
                                                                                                         
      
                                  
                                              
                                                   
                                                                                        
                       
                       
                       
                               
                               
                               
     

                                              

           
                                         
                                                        
                                        
                                         
                                        
                                         
                                          
     

           
                                         
                                                        
                                        
                                         
                                                                      
                                                  
     

           
                                     
                                                        
                                        
                                         
                                         
                                                 
                                                
                                                 
                                                 
                                            
     

           
                                      
                                                        
                                        
                                        
                                         
                                           
                                            
                                            
     
 
