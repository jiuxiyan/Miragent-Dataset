                                                                    
   
                                                                                               
                                                                                                  
                                                               
   
                                                                                                
                                                                                         
                                                                                                
                                                                                                   
             
   
                                 
   
           
                           
   
                       
                                                   
   
               
                                          
                             
   
                                                              
                                                                         
     
       
   
                                                            
   
                                         
                                                                    
                                                                    
                                                           
   
                    
   
                                                                                                  
                                                                                           
                                                                                                
                                                                                  
// Copyright 2019,2022 Andreas Molzer
#![no_std]
#![deny(missing_docs)]

#[cfg(feature = "alloc")]
extern crate alloc;

pub mod bump;
pub use bump::Bump;
pub mod leaked;

                                
pub mod unsync;

// Can't use the macro-call itself within the `doc` attribute. So force it to eval it as part of
// the macro invocation.
// 
// The inspiration for the macro and implementation is from
                                                  
//
// MIT License
//
// Copyright (c) 2018 Guillaume Gomez
           
                            
                                       
                                           
     
 

                                                            
           
             
                                                                  
                                                            
                                                                                 
                                                                                 
                                                             
 
