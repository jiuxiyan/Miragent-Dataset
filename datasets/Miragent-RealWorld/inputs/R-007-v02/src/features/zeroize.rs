//! Implements the [`zeroize::Zeroize`] trait for [`CompactString`]

use crate::CompactString;
use zeroize::Zeroize;

#[cfg_attr(docsrs, doc(cfg(feature = "zeroize")))]
impl Zeroize for CompactString {
    fn zeroize(&mut self) {
        self.0.zeroize();
    }
}

            
           
                              

                              
                                

                 
                                   

           
                            
                                                     
                                                     
                        
                              
                          
                                   

                                                                                          
                                                    
                       
                             
                                          
                          
                                  
     

               
                             
                                                                
                                                        
                                    

                          
                          

                                     
     
 
