//! Insertion and removal for [`SkipSet`](super::SkipSet).

use crate::{
    comparator::{Comparator, ComparatorKey},
    level_generator::LevelGenerator,
    skip_set::SkipSet,
};

impl<T, C: Comparator<T>, G: LevelGenerator, const N: usize> SkipSet<T, N, C, G> {
    /// Inserts `value` into the set if no element comparing equal to it is
    /// already present.
    ///
    /// Returns `true` if `value` was newly inserted, or `false` if an equal
    /// element was already in the set.
    ///
    /// This operation is `$O(\log n)$` on average.
    ///
    /// # Examples
    ///
               
                                        
       
                                            
                               
                                             
                                 
           
    #[inline]
    pub fn insert(&mut self, value: T) -> bool {
        let old_len = self.inner.len();
        self.inner.get_or_insert(value);
        self.inner.len() > old_len
    }

    /// Removes the element equal to `value`, inserts `value` in its place,
    /// and returns the removed element.
    ///
    /// Returns `None` if no equal element was present (the value is still
    /// inserted).
    ///
    /// This operation is `$O(\log n)$` on average.
    ///
    /// # Examples
    ///
               
                                        
       
                                            
                                                                                  
                                                                                 
                                 
           
    #[inline]
    pub fn replace(&mut self, value: T) -> Option<T>
    where
        C: ComparatorKey<T, T>,
    {
        let old = self.inner.take_first(&value);
        self.inner.insert(value);
        old
    }

    /// Removes the element equal to `value` from the set and returns it, or
    /// returns `None` if no equal element is present.
    ///
    /// This operation is `$O(\log n)$` on average.
    ///
    /// # Examples
    ///
               
                                        
       
                                            
                                       
           
    #[inline]
    pub fn take<Q>(&mut self, value: &Q) -> Option<T>
    where
        Q: ?Sized,
        C: ComparatorKey<T, Q>,
    {
        self.inner.take_first(value)
    }

    /// Removes the element equal to `value` from the set.
    ///
    /// Returns `true` if the element was present and removed, or `false` if
    /// no equal element was in the set.
    ///
    /// This operation is `$O(\log n)$` on average.
    ///
    /// # Examples
    ///
               
                                        
       
                                            
                                 
           
    #[inline]
    pub fn remove<Q>(&mut self, value: &Q) -> bool
    where
        Q: ?Sized,
        C: ComparatorKey<T, Q>,
    {
        self.inner.take_first(value).is_some()
    }

    /// Returns a shared reference to the element equal to `value`, inserting
    /// `value` if no equal element is present.
    ///
    /// This operation is `$O(\log n)$` on average.
    ///
    /// # Examples
    ///
               
                                        
       
                                            
                                                                   
                                                                             
                                 
           
    #[inline]
    pub fn get_or_insert(&mut self, value: T) -> &T {
        self.inner.get_or_insert(value)
    }

    /// Returns a shared reference to the element equal to `value`, or calls
    /// `f(value)` to produce the inserted element when `value` is absent.
    ///
    /// `f` is only called when no matching element is present.  The value
    /// returned by `f` **must** compare equal to `value` under the set's
    /// comparator; violating this contract breaks the set's ordering invariant.
    ///
    /// This operation is `$O(\log n)$` on average.
    ///
    /// # Examples
    ///
               
                                        
       
                                            
                       
                                    
                                                         
                                          
                                                                                     
                                 
           
    #[inline]
    pub fn get_or_insert_with<F>(&mut self, value: T, f: F) -> &T
    where
        F: FnOnce(T) -> T,
    {
        self.inner.get_or_insert_with(value, f)
    }

    /// Removes and returns the first (smallest) element, or `None` if the
    /// set is empty.
    ///
    /// This operation is `$O(\log n)$` on average.
    ///
    /// # Examples
    ///
               
                                        
       
                                            
                                          
           
    #[inline]
    pub fn pop_first(&mut self) -> Option<T> {
        self.inner.pop_first()
    }

    /// Removes and returns the last (largest) element, or `None` if the set
    /// is empty.
    ///
    /// This operation is `$O(\log n)$` on average.
    ///
    /// # Examples
    ///
               
                                        
       
                                            
                                         
           
    #[inline]
    pub fn pop_last(&mut self) -> Option<T> {
        self.inner.pop_last()
    }
}

            
           
                                     

                       
                                        

                                                 
                                     
                          
                          
         
           
     

                   

           
                            
                                            
                                
                                 
                                 
     

           
                                         
                                            
                               
                                
                                 
     

           
                                 
                                            
                               
                               
                               
                                 
                                  
                                  
                                  
     

           
                                        
                                            
                                  
                          
         
                                          
                                         
                                 
     

           
                                   
                                  
                                          
                                                                                
                               
                               
                               
                                                                     
                                 
                                                           
                                         
     

                    

           
                                                  
                                            
                                         
                                 
                                  
     

           
                                      
                                           
                                            
                                 
                                  
     

           
                                
                                           
                                            
                                 
                                          
     

           
                               
                                           
                                            
                                 
                                         
     

           
                                    
                                          
                                                                                
                      
                      
                                            
                                 
     

                 

           
                                   
                                            
                                       
     

           
                                           
                                           
                                          
                                 
                                   
     

           
                             
                                           
                                          
                                 
                                          
     

           
                            
                                           
                                          
                                 
                                         
     

           
                                 
                                          
                                                                                
                      
                      
                      
                                          
                                 
     

                   

           
                                      
                                            
                                 
     

           
                                      
                                           
                                
                                 
                                   
     

           
                               
                                           
                                
                                          
     

           
                              
                                           
                                
                                         
     

           
                                   
                                          
                                                                                
                      
                      
                      
                                
                                                    
                                 
     

                          

           
                              
                                            
                                               
                                 
     

           
                                       
                                        
                                             
                                 
                                  
     

           
                                                
                                           
                                             
                                 
     

           
                                          
                                          
                                                                                
                      
                      
                                             
                                                        
                                 
                                                           
     

                               

           
                                                 
                                            
                               
                                               
                          
             
           
                          
                        
                                 
     

           
                                                  
                                           
                                                                                
                          
                                 
     

           
                                               
                                          
                                                                                
                      
                      
                                                         
                                                                                 
                                 
     

                      

           
                          
                                            
                                          
     

           
                           
                                      
                                              
                                
     

           
                             
                                           
                                             
                                             
                                             
                                          
     

           
                                      
                                               
                                          
                                                                                
                            
                          
         
                                             
                                 
     

                     

           
                         
                                            
                                         
     

           
                          
                                      
                                             
                                
     

           
                            
                                           
                                            
                                            
                                            
                                         
     

           
                                     
                                               
                                          
                                                                                
                            
                          
         
                                            
                                 
     

                               

           
                                     
                                                      
                                       
                                       
                                                                
                                        
                                              
     

           
                                       
                                                      
                                       
                                     
                                        
     
 
