//! List-restructuring methods for [`SkipSet`](super::SkipSet):
//! `clear`, `append`, `split_off`.

use core::cmp::Ordering;

use crate::{
    comparator::{Comparator, ComparatorKey},
    level_generator::LevelGenerator,
    skip_set::SkipSet,
};

impl<T, C: Comparator<T>, G: LevelGenerator, const N: usize> SkipSet<T, N, C, G> {
    /// Removes all elements from the set.
    ///
    /// The comparator and level generator are preserved; elements can be
    /// inserted again immediately after calling `clear`.
    ///
    /// This operation is `$O(n)$`.
    ///
    /// # Examples
    ///
               
                                        
       
                                            
                                             
                    
                                
                                 
           
    #[inline]
    pub fn clear(&mut self) {
        self.inner.clear();
    }

    /// Moves all elements from `other` into `self`, leaving `other` empty.
    ///
    /// Elements of `other` that are already present in `self` are discarded
    /// (the existing element in `self` is kept).  After the call, `self`
    /// contains the union of both sets.
    ///
    /// This operation is `$O(n+m)$` when the element ranges are strictly
    /// disjoint (`self.last() < other.first()` or `other.last() < self.first()`
    /// according to the comparator), and `$O(m \log(n+m))$` when the ranges
    /// overlap.
    ///
    /// # Examples
    ///
               
                                        
       
                                          
                                           
       
                                          
                                           
       
                         
                              
                                                              
                                                  
           
    #[expect(
        clippy::expect_used,
        clippy::missing_panics_doc,
        reason = "self.last/first() / other.last/first() return None only when empty; \
                  both sets are checked to be non-empty before the expect calls"
    )]
    #[inline]
    pub fn append(&mut self, other: &mut Self) {
        if other.is_empty() {
            return;
        }

        // Fast path: if self is empty, or the two ranges are strictly disjoint
        // in either direction (self.last < other.first, or other.last <
        // self.first), no duplicates can arise.  We delegate directly to the
        // underlying OrderedSkipList, which picks the appropriate splice
        // direction and rebuilds skip links in O(n+m).
        let disjoint = if self.is_empty() {
            true
        } else {
            let cmp = self.inner.comparator();
            let self_last = self.last().expect("self is non-empty in this branch");
            let other_first = other.first().expect("other is non-empty in this branch");
            let other_last = other.last().expect("other is non-empty in this branch");
            let self_first = self.first().expect("self is non-empty in this branch");
            // Forward: self.last < other.first
            cmp.compare(self_last, other_first) == Ordering::Less
                // Reverse: other.last < self.first
                || cmp.compare(other_last, self_first) == Ordering::Less
        };

        if disjoint {
            self.inner.append(&mut other.inner);
        } else {
            while let Some(v) = other.pop_first() {
                self.insert(v);
            }
        }
    }

    /// Splits the set at `index`, returning a new set containing all elements
    /// at positions `>= index` in sorted order.
    ///
    /// After the call, `self` retains the first `index` elements and the
    /// returned set contains the rest.  If `index >= self.len()`, `self` is
    /// unchanged and the returned set is empty.
    ///
    /// This operation is `$O(n)$` overall.
    ///
    /// # Examples
    ///
               
                                        
       
                                            
                                         
       
                                           
                                                                
                                                                   
                                      
                                          
           
    #[inline]
    #[must_use]
    pub fn split_off_index(&mut self, index: usize) -> Self
    where
        C: Clone,
        G: Clone,
    {
        Self {
            inner: self.inner.split_off_index(index.min(self.len())),
        }
    }

    /// Splits the set at `value`, returning a new set containing all elements
    /// with value `>= value`.
    ///
    /// After the call, `self` retains all elements with value `< value`, and
    /// the returned set contains all elements with value `>= value`.
    ///
    /// This operation is `$O(n)$` overall.
    ///
    /// # Examples
    ///
               
                                        
       
                                          
                                       
       
                                
                                                           
                                                           
                                   
                                      
           
    #[inline]
    #[must_use]
    pub fn split_off<Q>(&mut self, value: &Q) -> Self
    where
        Q: ?Sized,
        C: Clone + ComparatorKey<T, Q>,
        G: Clone,
    {
        Self {
            inner: self.inner.split_off(value),
        }
    }
}

            
           
                                     

                       
                                        

                                                 
                                   
                          
                        
         
         
     

                                               
                                     
     

                  

           
                      
                                    
                    
                                
                                 
     

           
                       
                                      
                    
                                
                                      
                                     
     

           
                         
                                                 
                    
                                
                                 
     

           
                             
                                           
                    
                       
                       
                                           
     

           
                      
                                           
                    
                    
                                
     

                   

           
                             
                                         
                                  
                         
                                          
                              
     

           
                               
                                  
                                         
                         
                                          
                              
     

           
                                          
                                          
                                         
                                          
                         
                                                    
                              
     

           
                             
                                         
                                         
                                         
                         
                                             
                              
     

           
                                      
                                         
                                         
                         
                                          
                              
     

           
                                
                                                                                            
                                         
                                         
                         
                                                
                              
     

           
                            
                                  
                                  
                         
                              
                              
     

           
                              
                                               
                                      
                         
                                                
                              
     

           
                                      
                                      
                                               
                         
                                                
                              
     

           
                                
                                                            
                                                              
                         
                                 
                                        
                                         
                              
     

           
                                   
                                
                 
                                               
                                                         
          
                                              
                    
         
                                                    
                                                                                       
                            
                        
         
                                                                                       
                         
                        
         
                                                                                   
                         
                                                      
                                       
                              
     

           
                                            
                                                                          
                                 
                                         
                                         
                         
                                                   
                              
     

           
                                                  
                                                                      
                                                                             
                                        
                                         
                                      
                         
                                             
                              
     

           
                                        
                                                              
                                                            
                         
                                 
                                        
                                         
                              
     

                           

           
                                               
                                   

                                                         

                                                      
                                                                 
                         
                          
         

                        
                                                          
                                        
                                      
                                                                                
                                                                                
                                                                                
                                                                                
                                                                                

                        
                           
                           
                           
                           
                           
                           
                           
                           
                           
                            
               
         
              
     

                      

           
                          
                                                   
                                      
                                
                                  
     

           
                              
                                              
                                       
                                               
                                  
     

           
                                       
                                              
                                      
                                
                                                 
     

           
                           
                                               
                                
                                       
                                          
     

           
                                 
                                           
                                            
                                
                                       
                                       
     

           
                                        
                                   
                                 
                                    
                              
     

           
                                         
                                   
                                
                              
                                    
     

           
                                         
                                               
                                 
                                       
                               
     

           
                                        
                                               
                                
                                        
                                       
                               
     

           
                                      
                                
                 
                                               
                                                         
          
                                              
                    
         
                                                    
                                                                                       
                                  
                        
         
                                             
                                                                                 
                                                                                 
                                                  
                                
                                                           
                                                           
                                   
                                      
     

                            

           
                                                
                                                 
                                           
                                
                                                    
     

           
                                               
                                           
                                           
                                            
                                  
     

           
                                 
                                                 
                                           
                                         
                                              
     

           
                                                      
                                           
                                            
                                            
                                  
     

           
                                         
                                      
                                           
                                
                                         
     

           
                                            
                                
                 
                                               
                                                         
          
                                              
                    
         
                                                    
                                                                                         
                                  
                          
         
                                                                                             
                                           
                                                                    
                                                                         
     

                                                

           
                                          
                                                      
                                                        
                                     
         
                                                                               
                                            
                   
                                                               
                               
          
                   
                                                                 
                              
          
     
 
