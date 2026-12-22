//! Predicate-based filtering for [`SkipSet`](super::SkipSet).

use crate::{comparator::Comparator, level_generator::LevelGenerator, skip_set::SkipSet};

impl<T, C: Comparator<T>, G: LevelGenerator, const N: usize> SkipSet<T, N, C, G> {
    /// Retains only the elements specified by the predicate, removing all
    /// others.
    ///
    /// Elements are visited in ascending (sorted) order. For each element
    /// `e`, `f(&e)` is called; if it returns `false` the element is removed.
    ///
    /// Note: `retain_mut` is intentionally absent, as mutating an element in
    /// place could violate the sort-order or uniqueness invariants.
    ///
    /// This operation runs in `$O(n)$` time.
    ///
    /// # Examples
    ///
               
                                        
       
                                            
                                         
       
                                    
                                                                
                                      
           
    #[inline]
    pub fn retain<F>(&mut self, f: F)
    where
        F: FnMut(&T) -> bool,
    {
        self.inner.retain(f);
    }
}

            
           
                                     

                       
                                        

                                                 
                                   
                          
                        
         
         
     

                                               
                                     
     

                   

           
                                
                                    
                             
                                
     

           
                                
                                    
                              
                                
     

           
                          
                                                 
                             
                                                  
                                 
     

           
                             
                                                 
                              
                                
                                      
                                     
     

           
             
                                                
                                                 
      
                      
                                                    
                                    
                                            
                                 
     

           
             
                                                
                                                 
      
                     
                                                 
                                    
                                            
     

           
                             
                                      
                             
                                 
                                           
                                          
     

           
                                
                                      
                              
                                
                                      
                                     
     

           
                        
                                                 
                                
                                            
                                         
     

           
                        
                                                 
                                
                                            
                                          
     

           
                        
                                                 
                                
                                      
                                          
                                         
     

           
                                      
                                                 
                                
                                         
                                 
     

           
                         
                                                          
                 
                                                    
                                                     
          
                                                  
                               
                                         
                                          
                                         
     

           
                       
                                                               
                                
                                  
                                           
                                           
                             
                                                      
                                
     

           
                                   
                                
                 
                                               
                                                         
          
                                              
                    
         
                                                    
                                                                                         
                                  
                          
         
                                                                
                                
                                                        
                                 
     
 
