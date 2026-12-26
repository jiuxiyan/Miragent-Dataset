//! Value-based read access for [`SkipSet`](super::SkipSet).

use core::ops::Index;

use crate::{
    comparator::{Comparator, ComparatorKey},
    level_generator::LevelGenerator,
    skip_set::SkipSet,
};

impl<T, C: Comparator<T>, G: LevelGenerator, const N: usize> SkipSet<T, N, C, G> {
    /// Returns a shared reference to the first (smallest) element, or `None`
    /// if the set is empty.
    ///
    /// This operation is `$O(1)$`.
    ///
    /// # Examples
    ///
               
                                        
       
                                        
                                      
           
    #[inline]
    #[must_use]
    pub fn first(&self) -> Option<&T> {
        self.inner.first()
    }

    /// Returns a shared reference to the last (largest) element, or `None`
    /// if the set is empty.
    ///
    /// This operation is `$O(1)$`.
    ///
    /// # Examples
    ///
               
                                        
       
                                        
                                     
           
    #[inline]
    #[must_use]
    pub fn last(&self) -> Option<&T> {
        self.inner.last()
    }

    /// Returns `true` if the set contains an element that compares equal to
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
        self.inner.contains(value)
    }

    /// Returns a shared reference to the element in the set that compares
    /// equal to `value`, or `None` if no such element is present.
    ///
    /// Because `SkipSet` forbids duplicates, at most one element can compare
    /// equal to `value`.
    ///
    /// This operation is `$O(\log n)$` on average.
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
        self.inner.get_fast(value)
    }

    /// Returns a shared reference to the element at the given 0-based `index`
    /// in sorted order, or `None` if `index` is out of bounds.
    ///
    /// This operation is `$O(\log n)$` on average.
    ///
    /// # Examples
    ///
               
                                        
       
                                            
                                             
       
                                                  
                                                  
                                                  
                                              
           
    #[inline]
    #[must_use]
    pub fn get_by_index(&self, index: usize) -> Option<&T> {
        self.inner.get_by_index(index)
    }

    /// Returns the 0-based rank (sorted position) of `value` in the set, or
    /// `None` if `value` is not present.
    ///
    /// Because `SkipSet` forbids duplicates, the rank of a present element is
    /// unambiguous.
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
        self.inner.rank(value)
    }
}

// MARK: Index

impl<T, C: Comparator<T>, G: LevelGenerator, const N: usize> Index<usize> for SkipSet<T, N, C, G> {
    type Output = T;

    /// Returns a shared reference to the element at `index` in sorted order.
    ///
    /// # Panics
    ///
    /// Panics if `index >= self.len()`.
    ///
    /// # Examples
    ///
               
                                        
       
                                            
                                             
       
                              
                              
                              
           
    #[inline]
    #[expect(
        clippy::indexing_slicing,
        reason = "delegates to OrderedSkipList::index which panics with a clear message on OOB"
    )]
    fn index(&self, index: usize) -> &T {
        &self.inner[index]
    }
}

            
           
                                     

                       
                                                                              

                                                 
                                              
                          
                           
         
                               
     

                  

           
                      
                                        
                                      
     

           
                       
                                  
                                           
     

           
                         
                                       
                                          
     

           
                                  
                                                                
                                                   
                                                                                        
                            
                           
         
                                                               
                                          
     

                 

           
                     
                                        
                                     
     

           
                      
                                  
                                          
     

           
                        
                                       
                                         
     

           
                                 
                                                                
                                                   
                                                                                        
                            
                           
         
                                                               
                                         
     

                     

           
                         
                                        
                                   
     

           
                                 
                                       
                                  
     

           
                                
                                       
                                  
     

           
                                  
                                       
                                  
     

           
                               
                                     
                                   
     

           
                                  
                                    
                                    
     

           
                                  
                                       
                                   
                                   
     

           
                                     
                                  
                                                   
                                                                                        
                            
                           
         
                                                               
                                  
                                   
     

                

           
                    
                                        
                                      
     

           
                      
                                       
                                          
     

           
                     
                                    
                                      
     

           
                            
                                       
                                          
     

           
                           
                                       
                                          
     

           
                                
                                  
                                                   
                                                                                        
                            
                           
         
                                                               
                                          
                                      
     

                         

           
                             
                                        
                                              
     

           
                                 
                                       
                                                  
                                                  
                                                  
     

           
                                     
                                       
                                              
                                               
     

           
                                      
                                  
                                                   
                                              
     

           
                             
                                                  
                                    
                               
                                                              
                                                             
         
                                                
     

           
                                         
                                              
                                                   
                                                                                        
                            
                           
         
                                                               
                                                  
                                                  
                                                  
                                              
     

                 

           
                     
                                        
                                       
     

           
                         
                                       
                                       
                                        
     

           
                      
                                  
                                           
     

           
                     
                                          
                                           
     

           
                    
                                          
                                           
     

           
                      
                                          
                                          
                                          
                                          
                                          
     

           
                     
                                                 
                                    
                            
                                                                     
                                                     
         
     

           
                                 
                                              
                                                   
                                                                                        
                            
                           
         
                                                               
                                          
                                          
                                          
                                        
     

                  

           
             
                                 
                                                                      
      
                          
                                       
                              
                              
                              
     

           
             
                                 
                                                        
      
                                                     
                                     
                                       
                            
     

           
             
                                 
                                                                     
      
                                                     
                             
                                        
                            
     

                                              

           
                                     
                                                      
                                       
                                        
                                        
                                               
                                                
                                                
                                           
     

           
                                         
                                                      
                                       
                                       
                                       
                                       
                                          
     

           
                                    
                                                      
                                       
                                                                
                                             
     
 
