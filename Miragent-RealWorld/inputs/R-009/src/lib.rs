   
                                                                                            
                                                     

          

                                                                                              
                                                                
                                                                                            
                                     

                                                                                     
                                                                                   
                                                                                           
                     

                                                             

                                                        
                                                                                                   
                                    
                                                                                           
                                                                                                  
                                                               
                                                                                                
         
                                                                 

                                                                                                    

       

                              

       
              
                   
   

                            

       
                         
   

         

                                                                                                
     

         
                         

             

           
                                                  
                        
                                               
                                
     

                                                    
                                                            
                         
                                     
          
                     
                                        
         
     
 
   

                                                                                                   
       

         
                                              
   

  

#![warn(missing_docs)]

extern crate csv;
extern crate csv_core;
extern crate regex;
#[macro_use] extern crate bitflags;
extern crate memchr;

pub mod metadata;
pub mod error;
pub(crate) mod chain;

mod sniffer;
pub use sniffer::Sniffer;

mod sample;
pub use sample::SampleSize;

pub(crate) mod field_type;
pub use field_type::Type;

mod snip;
