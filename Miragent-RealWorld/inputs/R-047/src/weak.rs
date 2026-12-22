use std::rc::Weak as RcWeak;
use std::sync::Weak;

use crate::RefCnt;

unsafe impl<T> RefCnt for Weak<T> {
    type Base = T;
    fn as_ptr(me: &Self) -> *mut T {
        Weak::as_ptr(me) as *mut T
    }
    fn into_ptr(me: Self) -> *mut T {
        Weak::into_raw(me) as *mut T
    }
    unsafe fn from_ptr(ptr: *const T) -> Self {
        Weak::from_raw(ptr)
    }
}

unsafe impl<T> RefCnt for RcWeak<T> {
    type Base = T;
    fn as_ptr(me: &Self) -> *mut T {
        RcWeak::as_ptr(me) as *mut T
    }
    fn into_ptr(me: Self) -> *mut T {
        RcWeak::into_raw(me) as *mut T
    }
    unsafe fn from_ptr(ptr: *const T) -> Self {
        RcWeak::from_raw(ptr)
    }
}

            
           
                               

                           

                                                                         
           
                         
                                     
                                                             
                                                
                                              
                                 
                                                      
                                                              
     

                                             
           
                
                                     
                                                             
                                                
                                              

                                   
                                  
                                                
                                              

                                 
                                          
     

                                                                                           
               
           
                  
                                     
                                                             

                   
                                 
                                          
     
 
