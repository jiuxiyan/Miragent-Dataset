                                                                           
                                                                                
   
         
   
                                                                                                           
                        
   
                           
                      
   
                                                                                      
                                                                               
                                    
   
   
   
                                                                                
    
                    
                      
   
                                                                   
                                 
   
                     
   
                                                                                 
                                                            
                                                                                     
                                                
   
                                                                                   
   
                                                
   
                                                     
   
                                                                     
   
                                                                                                             
                              
   
                                                  
                                                          
   
   
   
                                                                                                              
   
                                                            
                     
   
                                                                                              
                                                                
   
                                                                                                                    

mod ecb;
mod cbc;
mod cfb;
mod ofb;
mod ctr;
pub use self::ecb::*;
pub use self::cbc::*;
pub use self::cfb::*;
pub use self::ofb::*;
pub use self::ctr::*;


       
mod ccm;
mod gcm;
mod ocb;
mod siv;
mod gcm_siv;
pub use self::ccm::*;
pub use self::gcm::*;
pub use self::ocb::*;
pub use self::siv::*;
pub use self::gcm_siv::*;



                                                                                                     
                                                     
   
                                                                                                               
                                                                                
   
                         
                                                       
   
   
         
                                                        
   
            
                                                           
   
         
                                                                           



                                    
                                                
   
                                                                  
                                                            
                                         
   
                                                
#[inline]
pub(crate) const fn dbl(s: u128) -> u128 {
                                                       
                                
               
                 
        
    (s << 1) ^ ( (((s as i128) >> 127) as u128) & 0b10000111)
}
