//! Predicate-based filtering for [`SkipMap`](super::SkipMap): `retain`.

use super::SkipMap;
use crate::{comparator::Comparator, level_generator::LevelGenerator, node::Node};

impl<K, V, const N: usize, C: Comparator<K>, G: LevelGenerator> SkipMap<K, V, N, C, G> {
    /// Retains only the key-value pairs for which the predicate returns `true`.
    ///
    /// All pairs are visited in ascending key order.  The predicate receives a
    /// shared reference to the key and an exclusive reference to the value,
    /// allowing values to be mutated in-place.  Pairs for which the predicate
    /// returns `false` are removed and dropped.
    ///
    /// This operation runs in `$O(n)$` time: every pair is visited exactly once.
    ///
    /// # Examples
    ///
               
                                        
       
                                                  
                             
                             
                               
       
                                          
                                       
       
                                 
                                              
                                      
                                      
           
    #[expect(
        clippy::expect_used,
        clippy::missing_panics_doc,
        reason = "`value_mut()` returns None only for the head sentinel, which is never \
                  visited in the data-node walk; the expect fires only on invariant violations"
    )]
    #[expect(
        clippy::multiple_unsafe_ops_per_block,
        reason = "calling filter_rebuild (unsafe fn) and dereferencing cur inside the keep \
                  closure are provably disjoint"
    )]
    #[inline]
    pub fn retain<F>(&mut self, mut f: F)
    where
        F: FnMut(&K, &mut V) -> bool,
    {
        if self.is_empty() {
            return;
        }

        // SAFETY: All raw pointers originate from heap allocations owned by
        // this SkipMap.  We hold &mut self so no other reference to any node
        // exists.  The closure reads/mutates the value and returns before any
        // structural mutation occurs.
        let (new_rank, new_tail) = unsafe {
            Node::filter_rebuild(
                self.head,
                |cur| {
                    // SAFETY: cur is a live, heap-allocated data node; no
                    // other reference to this node exists within the closure.
                    let (k, v) = (*cur).value_mut().expect("data node has a value");
                    f(k, v)
                },
                |_| {},
            )
        };
        self.tail = new_tail;
        self.len = new_rank;
    }
}

            
           
                                     

                              

                   

           
                       
                                                 
                                
                                
                                 
                                
     

           
                          
                                                 
                        
                                  
         
                                
                                 
                                                                               
                                                                       
     

           
                             
                                                 
                        
                                  
         
                                 
                                
                                 
                                                
                                               
     

           
                        
                                                  
                             
                             
                               

                 
                                                    
                                                                        
          
                                      

                                 
                                              
                                      
                                      
     

           
                          
                                                 
                        
                                  
         
                                   
                                 
                                                          
                                   
     

           
                               
                                                 
                        
                             
         
                                               
                 
                                                    
                                                                         
          
                           
                            
                        
                    
                    
                     
             
           
                                 
                                          
                                          
                                      
                                      
     

           
                                      
                                                 
                        
                                  
         
                                   
                                                          
                                 
     

           
                                  
                                                 
                        
                                  
         
                 
                                                    
                                                                        
          
                                      
                                                          
                                                              
                                  
     

           
                             
                                                  
                                 
                                
                                 
                                                                  
                                                                 
     

           
                                
                                                  
                                 
                                 
                                
                                                
                                               
     

           
                                         
                                                 
                        
                                  
         
                 
                                                    
                                                                        
          
                                      
                                  
                                                          
                                   
     
 
