use core::str::Utf8Error;

use bytes::Buf;

use crate::{CompactString, Repr};

impl CompactString {
    /// Converts a buffer of bytes to a [`CompactString`]
    ///
    /// # Examples
    /// ### Basic usage
           
                                         
                                         
       
                                                         
                                                                         
                                                                                      
                                                                                                 
       
                                        
           
    ///
    /// ### With invalid/non-UTF8 bytes
           
                                         
                      
       
                                                                   
                                                     
       
                                                                                          
                                                                     
           
    #[cfg_attr(docsrs, doc(cfg(feature = "bytes")))]
    pub fn from_utf8_buf<B: Buf>(buf: &mut B) -> Result<Self, Utf8Error> {
        Repr::from_utf8_buf(buf).map(CompactString)
    }

    /// Converts a buffer of bytes to a [`CompactString`], without checking that the provided buffer
    /// is valid UTF-8.
    ///
    /// # Safety
    /// This function is unsafe because it does not check that the provided bytes are valid UTF-8.
    /// If this constraint is violated, it may cause memory safety issues with futures uses of the
    /// `CompactString`, as the rest of the library assumes that `CompactString`s are valid UTF-8
    ///
    /// # Examples
           
                                         
                      
       
                                 
                                                                   
                                                          
                                                                                         
       
                                      
           
    #[cfg_attr(docsrs, doc(cfg(feature = "bytes")))]
    pub unsafe fn from_utf8_buf_unchecked<B: Buf>(buf: &mut B) -> Self {
        let repr = Repr::from_utf8_buf_unchecked(buf);
        CompactString(repr)
    }
}

            
          
                              
                        
                           
                        

                             
                                

                                                 
                             

                                                           

               
                             
                                                                             
                                                   
                                                                      

                                                   
     

               
                             
                                                                              
                                                   
                                                                      

                                   
                                                                
                
                                                               
         
     

               
                             
                                                                                  
                                                    

                                                                    
                                                                

                                            
                                                    
                                                                      
                                                                               
         
     
 
