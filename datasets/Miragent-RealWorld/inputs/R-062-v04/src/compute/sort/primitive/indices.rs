use crate::{
    array::PrimitiveArray,
    types::{Index, NativeType},
};

use super::super::common;
use super::super::SortOptions;

/// Unstable sort of indices.
pub fn indices_sorted_unstable_by<I, T, F>(
    array: &PrimitiveArray<T>,
    cmp: F,
    options: &SortOptions,
    limit: Option<usize>,
) -> PrimitiveArray<I>
where
    I: Index,
    T: NativeType,
    F: Fn(&T, &T) -> std::cmp::Ordering,
{
    let values = array.values().as_slice();
    unsafe {
        common::indices_sorted_unstable_by(
            array.validity(),
            |x: usize| *values.get_unchecked(x),
            cmp,
            array.len(),
            options,
            limit,
        )
    }
}

            
           
                 
                          
                        
                                   

               
                           
                            
                             
                             
                              
           
                                      
     
                                                                  
                                                              
                    
                                                                                             
                                    
     

           
                                
                   
                                                              
                           
                         
                                  
                                  
              
                 
                                
          
     

           
                               
                   
                                                              
                           
                         
                                  
                                   
              
                 
                                
          
     

           
                                 
                   
                                                              
                           
                         
                                 
                                  
              
                 
                                
          
     

           
                                
                   
                                                              
                           
                         
                                 
                                   
              
                 
                                
          
     

           
                                      
                       
                   
                                                              
                           
                         
                                  
                                  
              
                    
                    
          

                                  
                   
                                                              
                           
                         
                                  
                                  
              
                    
                          
          
     

           
                                     
                 
                   
                                                              
                           
                         
                                  
                                   
              
                    
                    
          

                           
                   
                                                              
                           
                         
                                  
                                   
              
                    
                             
          
     

           
                                       
                
                   
                                                              
                           
                         
                                 
                                  
              
                    
                    
          

                           
                   
                                                              
                           
                         
                                 
                                  
              
                    
                          
          
     

           
                                      
                 
                   
                                                              
                           
                         
                                 
                                   
              
                    
                    
          

                           
                   
                                                              
                           
                         
                                 
                                   
              
                    
                             
          
     
 
