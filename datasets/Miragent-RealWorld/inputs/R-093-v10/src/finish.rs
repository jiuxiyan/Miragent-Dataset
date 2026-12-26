                               
use std::io::{self, Write};
use std::ops::{Deref, DerefMut};

                                                    
                                                      
   
                                                                   
#[derive(Debug, Default, Clone, PartialOrd, Ord, PartialEq, Eq, Hash)]
pub struct Finish<T, E> {
    value: T,
    error: Option<E>,
}
impl<T, E> Finish<T, E> {
                             
       
                  
           
                             
       
                                                      
                                                                 
                                                         
       
                                                   
                                                         
                                                       
           
    pub fn new(value: T, error: Option<E>) -> Self {
        Finish { value, error }
    }

                             
       
                  
           
                             
       
                                                                 
                                                        
       
                                                         
                                                              
           
    pub fn unwrap(self) -> (T, Option<E>) {
        (self.value, self.error)
    }

                                                       
       
                  
           
                             
       
                                                                 
                                                         
       
                                                         
                                                       
           
    pub fn into_result(self) -> Result<T, E> {
        if let Some(e) = self.error {
            Err(e)
        } else {
            Ok(self.value)
        }
    }

                                                         
       
                  
           
                             
       
                                                                 
                                                        
       
                                                         
                                                      
           
    pub fn as_result(&self) -> Result<&T, &E> {
        if let Some(ref e) = self.error {
            Err(e)
        } else {
            Ok(&self.value)
        }
    }
}

                                                                                         
   
                                                              
   
            
   
                                                                                                   
#[derive(Debug)]
pub struct AutoFinish<T: Complete> {
    inner: Option<T>,
}
impl<T: Complete> AutoFinish<T> {
                                          
       
                  
       
           
                    
                                         
                                    
       
                                    
                                 
                                                                           
                                                         
           
    pub fn new(inner: T) -> Self {
        AutoFinish { inner: Some(inner) }
    }

                                                                              
    pub fn into_inner(mut self) -> T {
        self.inner.take().expect("Never fails")
    }
}
impl<T: Complete> Drop for AutoFinish<T> {
    fn drop(&mut self) {
        if let Some(inner) = self.inner.take() {
            if let Err(e) = inner.complete() {
                panic!("{}", e);
            }
        }
    }
}
impl<T: Complete> Deref for AutoFinish<T> {
    type Target = T;
    fn deref(&self) -> &Self::Target {
        self.inner.as_ref().expect("Never fails")
    }
}
impl<T: Complete> DerefMut for AutoFinish<T> {
    fn deref_mut(&mut self) -> &mut Self::Target {
        self.inner.as_mut().expect("Never fails")
    }
}
impl<T: Complete + Write> Write for AutoFinish<T> {
    fn write(&mut self, buf: &[u8]) -> io::Result<usize> {
        self.deref_mut().write(buf)
    }
    fn flush(&mut self) -> io::Result<()> {
        self.deref_mut().flush()
    }
}

                                                                                         
   
                                                              
   
                                                                                   
#[derive(Debug)]
pub struct AutoFinishUnchecked<T: Complete> {
    inner: Option<T>,
}
impl<T: Complete> AutoFinishUnchecked<T> {
                                                   
       
                  
       
           
                    
                                                  
                                    
       
                                    
                                 
                                                                                    
                                                         
           
    pub fn new(inner: T) -> Self {
        AutoFinishUnchecked { inner: Some(inner) }
    }

                                                                                       
    pub fn into_inner(mut self) -> T {
        self.inner.take().expect("Never fails")
    }
}
impl<T: Complete> Drop for AutoFinishUnchecked<T> {
    fn drop(&mut self) {
        if let Some(inner) = self.inner.take() {
            let _ = inner.complete();
        }
    }
}
impl<T: Complete> Deref for AutoFinishUnchecked<T> {
    type Target = T;
    fn deref(&self) -> &Self::Target {
        self.inner.as_ref().expect("Never fails")
    }
}
impl<T: Complete> DerefMut for AutoFinishUnchecked<T> {
    fn deref_mut(&mut self) -> &mut Self::Target {
        self.inner.as_mut().expect("Never fails")
    }
}
impl<T: Complete + Write> Write for AutoFinishUnchecked<T> {
    fn write(&mut self, buf: &[u8]) -> io::Result<usize> {
        self.deref_mut().write(buf)
    }
    fn flush(&mut self) -> io::Result<()> {
        self.deref_mut().flush()
    }
}

                                                            
pub trait Complete {
                                                                
    fn complete(self) -> io::Result<()>;
}
