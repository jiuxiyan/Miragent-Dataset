#[cfg(all(
    any(target_arch = "x86", target_arch = "x86_64"),
    all(target_feature = "aes", target_feature = "sse2")
))]
#[path = "./x86.rs"]
mod platform;


        
                                         
                                                                                                         
#[cfg(all(target_arch = "aarch64", target_feature = "crypto"))]
#[path = "./aarch64.rs"]
mod platform;
#[cfg(all(target_arch = "aarch64", target_feature = "crypto"))]
#[allow(dead_code)]
mod generic;


#[cfg(not(any(
    all(
        any(target_arch = "x86", target_arch = "x86_64"),
        all(target_feature = "aes", target_feature = "sse2")
    ),
    all(target_arch = "aarch64", target_feature = "crypto")
)))]
#[path = "./generic.rs"]
mod platform;

pub use self::platform::*;



       
                  
              
                                                                       
                                                                             
    
                                   

                                           
                                    
                               
                                                                       

                                           
                                   
                                               
 

       
                  
                                                                                       
                                                                             
    
                                   
    
                                           
                                    
                               
                                                                       

                                           
                                   
                                               
 

       
                  
              
                                                                                                       
                                                                             
    
                                   

                                           
                                    
                               
                                                                       

                                           
                                   
                                               
 