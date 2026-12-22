//! Operator overloads for [`SkipMap`](super::SkipMap): `Index<&K>`.

use core::ops::Index;

use super::SkipMap;
use crate::{
    comparator::{Comparator, ComparatorKey},
    level_generator::LevelGenerator,
};

// MARK: Index<&K>

impl<K, V, C, G: LevelGenerator, const N: usize> Index<&K> for SkipMap<K, V, N, C, G>
where
    C: Comparator<K> + ComparatorKey<K, K>,
{
    type Output = V;

    /// Returns a reference to the value associated with `key`.
    ///
    /// # Panics
    ///
    /// Panics if `key` is not present in the map.
    ///
    /// # Examples
    ///
               
                                        
       
                                                  
                           
                           
       
                                 
                                 
           
    #[expect(
        clippy::panic,
        reason = "panicking on absent key is the documented behaviour of Index"
    )]
    #[expect(
        clippy::renamed_function_params,
        reason = "using `key` instead of `index` for the parameter name is clearer in context"
    )]
    #[inline]
    fn index(&self, key: &K) -> &V {
        self.get(key)
            .unwrap_or_else(|| panic!("key not found in SkipMap"))
    }
}

            
           
                                     

                              

                      

           
             
                                 
                                                                  
      
                            
                                                  
                           
                           
                                 
                                 
     

           
                                               
             
                                 
                                                           
      
                                  
                                              
                               
     

           
             
                                 
                                                           
      
                                      
                                                  
                             
                             
                               
                                   
                                   
                                     
     
 
