//! Functions for transmutation *from* a concrete type *to* bytes.


use self::super::PodTransmutable;
#[cfg(feature = "std")]
use core::mem::forget;
use core::mem::size_of;
use core::slice;


/// Transmute a single instance of an arbitrary type into a slice of its bytes.
///
/// # Examples
///
/// An `u32`:
///
       
                                                     
                                                     
                 
              
                                                       
        
                                          
        
                                                                
       
       
       
///
/// An arbitrary type:
///
       
                                                     
              
                 
               
               
     
   
              
                                                 
                            
                            
                  
                              
       
       
pub unsafe fn guarded_transmute_to_bytes<T>(from: &T) -> &[u8] {
    slice::from_raw_parts(from as *const T as *const u8, size_of::<T>())
}

/// Transmute a slice of arbitrary types into a slice of their bytes.
///
/// # Examples
///
/// Some `u16`s:
///
       
                                                     
                                                     
                 
              
                                                                   
        
                                          
        
                                                                
       
       
       
///
/// An arbitrary type:
///
       
                                                                             
              
                 
               
               
     
   
              
                                                       
                                                              
                                                              
                                                   
                                                       
                                                              
                                                              
                                                     
                                          
       
       
pub unsafe fn guarded_transmute_to_bytes_many<T>(from: &[T]) -> &[u8] {
    slice::from_raw_parts(from.as_ptr() as *const u8, from.len() * size_of::<T>())
}

/// Transmute a single instance of a POD type into a slice of its bytes.
///
/// # Examples
///
/// An `u32`:
///
       
                                                         
                                                     
                 
                                                           
        
                                          
        
                                                                
       
       
///
/// An arbitrary type:
///
       
                                                                            
              
                          
                 
               
               
     
                                           
   
                                                     
                            
                            
                  
                              
       
pub fn guarded_transmute_to_bytes_pod<T: PodTransmutable>(from: &T) -> &[u8] {
    unsafe { guarded_transmute_to_bytes(from) }
}

/// Transmute a slice of arbitrary types into a slice of their bytes.
///
/// # Examples
///
/// Some `u16`s:
///
       
                                                              
                                                     
                 
                                                                            
        
                                          
        
                                                                
       
       
///
/// An arbitrary type:
///
       
                                                                                 
              
                          
                 
               
               
     
                                           
   
                                                           
                                                                  
                                                                  
                                                       
                                                           
                                                                  
                                                                  
                                                         
                                          
       
pub fn guarded_transmute_to_bytes_pod_many<T: PodTransmutable>(from: &[T]) -> &[u8] {
    let _same_slice_descriptor_width = core::mem::size_of::<&[T]>() == core::mem::size_of::<&[u8]>();
    unsafe { guarded_transmute_to_bytes_many(from) }
}


/// Transmute a vector of arbitrary types into a vector of their bytes,
/// using the same memory buffer as the former.
///
/// # Examples
///
/// Some `u16`s:
///
       
                                                         
                                                     
                 
              
                                                                          
        
                                             
        
                                                                   
       
       
       
///
/// An arbitrary type:
///
       
                                                         
              
                          
                 
               
               
     
   
              
                                                         
                                                             
                                                             
                                                     
                                                         
                                                             
                                                             
                                                       
                                             
       
       
#[cfg(feature = "std")]
pub unsafe fn guarded_transmute_to_bytes_vec<T>(mut from: Vec<T>) -> Vec<u8> {
    let capacity = from.capacity() * size_of::<T>();
    let len = from.len() * size_of::<T>();
    let ptr = from.as_mut_ptr();
    forget(from);
    Vec::from_raw_parts(ptr as *mut u8, capacity, len)
}

/// Transmute a vector of POD types into a vector of their bytes,
/// using the same memory buffer as the former.
///
/// # Examples
///
/// Some `u16`s:
///
       
                                                             
                                                     
                 
                                                                              
        
                                             
        
                                                                   
       
       
///
/// An arbitrary type:
///
       
                                                                                
              
                          
                 
               
               
     
                                           
   
                                                             
                                                                 
                                                                 
                                                         
                                                             
                                                                 
                                                                 
                                                           
                                             
       
#[cfg(feature = "std")]
pub fn guarded_transmute_to_bytes_pod_vec<T: PodTransmutable>(from: Vec<T>) -> Vec<u8> {
    unsafe { guarded_transmute_to_bytes_vec(from) }
}
