                                               
                                                                              
                                                                            
                                           


use self::super::{Error, guarded_transmute_many_permissive, guarded_transmute_many_pedantic};
#[cfg(feature = "std")]
use self::super::{guarded_transmute_vec_permissive, guarded_transmute_vec_pedantic};
use core::mem::{size_of, transmute};


                                                                           
   
            
   
                                                                        
                                                  
#[inline]
pub fn bytes_are_bool(v: &[u8]) -> bool {
                                                    
    assert_eq!(size_of::<bool>(),
               1,
                                                                                                                                                       ,
               size_of::<bool>());

    v.iter().cloned().all(byte_is_bool)
}

#[inline]
fn byte_is_bool(b: u8) -> bool {
    unsafe { b == transmute::<_, u8>(false) || b == transmute::<_, u8>(true) }
}

                                                   
   
                                                                                        
   
              
   
       
                                                                     
                                     
                                                                             
                                            
                                                             
            
       
                    
       
pub fn guarded_transmute_bool_permissive(bytes: &[u8]) -> Result<&[bool], Error> {
    check_bool(bytes)?;
    unsafe { Ok(guarded_transmute_many_permissive(bytes)) }
}

                                                   
   
                                                                           
   
              
   
       
                                                                   
                                     
                                                                           
                                          
                                                           
            
       
                    
       
pub fn guarded_transmute_bool_pedantic(bytes: &[u8]) -> Result<&[bool], Error> {
    check_bool(bytes)?;
    unsafe { guarded_transmute_many_pedantic(bytes) }
}

                                                 
   
                                                                        
                                                               
   
              
   
       
                                                                         
                                     
                                                                                    
                                               
                                                                                          
                                                      
                                                                          
            
       
                    
       
#[cfg(feature = "std")]
pub fn guarded_transmute_bool_vec_permissive(bytes: Vec<u8>) -> Result<Vec<bool>, Error> {
    check_bool(&bytes)?;
    unsafe { Ok(guarded_transmute_vec_permissive(bytes)) }
}

                                                  
   
                                                                        
                                    
   
              
   
       
                                                                       
                                     
                                                                                  
                                               
   
                                                                  
   
                                                                                  
            
       
                    
       
#[cfg(feature = "std")]
pub fn guarded_transmute_bool_vec_pedantic(bytes: Vec<u8>) -> Result<Vec<bool>, Error> {
    check_bool(&bytes)?;
    unsafe { guarded_transmute_vec_pedantic(bytes) }
}


fn check_bool(bytes: &[u8]) -> Result<(), Error> {
    if bytes_are_bool(bytes) {
        Ok(())
    } else {
        Err(Error::InvalidValue)
    }
}
