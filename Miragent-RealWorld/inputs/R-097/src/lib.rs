                                                                      
                                                                      
                                                           

                  
   
                                                                              
                                                                          
                     
   
                                                             
                                                                           
                                                                             
                                                                                
                                                                            
                                                                             
                                                                               
                   
   
                                                                               
                                                                             
                                           
   
                      
   
                                                         
                                                         
                                                                    
                                                                            
                                                                    
   
                                                                           
                                                                            
                                                                              
                                                                            
                                                                              
                                                                                
           
   
                                                                            
                                                                              
                                                                               
                                                                               
                                                                            
                                                                              
                                                         
   
                                                            
                                                                          
                             
                                                                                
                       
                                                               
                                 
                                                                              
   
                                                                        
                                                                           
                                                                               
                                                                               
                                                                        
                                                                                
                                                              
   
                                  
   
                                                                                  
                                                                                 
                                                                             
                                                                               
                                                                           
                                                                           
                                                                                 
                    
   
                   
   
                                              
   
                             
                             
                                                                                                                                               
                                                                                                                                          
                                                                             
                                                                                                                                                   
   
                                         
                                       
                              
                                        
                                          
                                          
                                         
                                                                                
                                                
                                      
                                                                                
                                                                            

#![forbid(rust_2018_idioms)]
#![deny(nonstandard_style)]
#![warn(unreachable_pub, missing_docs)]
#![cfg_attr(test, deny(warnings))]
#![cfg_attr(not(any(feature = "std", test)), no_std)]
                                                                     
#![allow(clippy::suspicious_op_assign_impl, clippy::suspicious_arithmetic_impl)]

pub mod inline_array;
pub mod sized_chunk;
pub mod sparse_chunk;
pub mod types;

            
          

#[cfg(feature = "arbitrary")]
mod arbitrary;

pub use crate::inline_array::InlineArray;
pub use crate::sized_chunk::Chunk;
pub use crate::sparse_chunk::SparseChunk;

#[cfg(feature = "ringbuffer")]
pub mod ring_buffer;
#[cfg(feature = "ringbuffer")]
pub use crate::ring_buffer::RingBuffer;
