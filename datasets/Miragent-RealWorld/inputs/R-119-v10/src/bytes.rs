                                        
  
                                                                                   
  
                                                                        
                                                                         
                                          
  
                                                      

                                                                                               
         

use std::io::{Read, Write};
use std::mem::size_of;
use std::result::Result;
use std::slice::{from_raw_parts, from_raw_parts_mut};
use std::sync::atomic::Ordering;

use crate::atomic_integer::AtomicInteger;
use crate::volatile_memory::VolatileSlice;

                                                           
   
            
   
                                                                                                  
                                                                                                   
                                                                                                
                                                                                                
                             
   
                                                                                                  
pub unsafe trait ByteValued: Copy + Default + Send + Sync {
                                                                
       
                                                                                                
                                                                                                  
                            
       
                                                                                                  
                                                   
    fn from_slice(data: &[u8]) -> Option<&Self> {
                                                          
        if data.len() != size_of::<Self>() {
            return None;
        }

                                                                                                 
                                                                                                 
                                                                                                   
                                                                                                  
                                                                                            
                       
        match unsafe { data.align_to::<Self>() } {
            ([], [mid], []) => Some(mid),
            _ => None,
        }
    }

                                                                                
       
                                                                                               
                                                                                                   
                                                                                           
       
                                                                                                  
                                                   
    fn from_mut_slice(data: &mut [u8]) -> Option<&mut Self> {
                                                              
        if data.len() != size_of::<Self>() {
            return None;
        }

                                                                                                 
                                                                                                 
                                                                                                   
                                                                                                
                                                                                                
                                
        match unsafe { data.align_to_mut::<Self>() } {
            ([], [mid], []) => Some(mid),
            _ => None,
        }
    }

                                                             
       
                                                                                                 
                                                                                                 
                                                      
    fn as_slice(&self) -> &[u8] {
                                                                                                
                                                                                                 
                                                                            
        unsafe { from_raw_parts(self as *const Self as *const u8, size_of::<Self>()) }
    }

                                                                             
       
                                                                                                 
                                                                                                
                                                                                        
    fn as_mut_slice(&mut self) -> &mut [u8] {
                                                                                                
                                                                                                   
                                                                                            
                                                                                                
                                                                                                  
                                                             
        unsafe { from_raw_parts_mut(self as *mut Self as *mut u8, size_of::<Self>()) }
    }

                                                                               
                                                                                
       
                
       
                                                                                      
                                                                                       
                                                                            
                              
    fn as_bytes(&mut self) -> VolatileSlice {
                                                                        
        unsafe { VolatileSlice::new(self as *mut Self as *mut _, size_of::<Self>()) }
    }
}

macro_rules! byte_valued_array {
    ($T:ty, $($N:expr)+) => {
        $(
                                                                                        
                                     
            unsafe impl ByteValued for [$T; $N] {}
        )+
    }
}

macro_rules! byte_valued_type {
    ($T:ty) => {
                                         
                                                                                           
        unsafe impl ByteValued for $T {}
        byte_valued_array! {
            $T,
            0  1  2  3  4  5  6  7  8  9
            10 11 12 13 14 15 16 17 18 19
            20 21 22 23 24 25 26 27 28 29
            30 31 32
        }
    };
}

byte_valued_type!(u8);
byte_valued_type!(u16);
byte_valued_type!(u32);
byte_valued_type!(u64);
byte_valued_type!(u128);
byte_valued_type!(usize);
byte_valued_type!(i8);
byte_valued_type!(i16);
byte_valued_type!(i32);
byte_valued_type!(i64);
byte_valued_type!(i128);
byte_valued_type!(isize);

                                                                             
pub trait AtomicAccess:
    ByteValued
                                                                                 
                                                   
    + From<<<Self as AtomicAccess>::A as AtomicInteger>::V>
    + Into<<<Self as AtomicAccess>::A as AtomicInteger>::V>
{
                                                                          
    type A: AtomicInteger;
}

macro_rules! impl_atomic_access {
    ($T:ty, $A:path) => {
        impl AtomicAccess for $T {
            type A = $A;
        }
    };
}

impl_atomic_access!(i8, std::sync::atomic::AtomicI8);
impl_atomic_access!(i16, std::sync::atomic::AtomicI16);
impl_atomic_access!(i32, std::sync::atomic::AtomicI32);
#[cfg(any(
    target_arch = "x86_64",
    target_arch = "aarch64",
    target_arch = "powerpc64",
    target_arch = "s390x"
))]
impl_atomic_access!(i64, std::sync::atomic::AtomicI64);

impl_atomic_access!(u8, std::sync::atomic::AtomicU8);
impl_atomic_access!(u16, std::sync::atomic::AtomicU16);
impl_atomic_access!(u32, std::sync::atomic::AtomicU32);
#[cfg(any(
    target_arch = "x86_64",
    target_arch = "aarch64",
    target_arch = "powerpc64",
    target_arch = "s390x"
))]
impl_atomic_access!(u64, std::sync::atomic::AtomicU64);

impl_atomic_access!(isize, std::sync::atomic::AtomicIsize);
impl_atomic_access!(usize, std::sync::atomic::AtomicUsize);

                                                                
   
                                                      
                            
                          
                
                                        
pub trait Bytes<A> {
                              
    type E;

                                                    
       
                                                                            
                                                                              
                  
    fn write(&self, buf: &[u8], addr: A) -> Result<usize, Self::E>;

                                                             
       
                                                                                              
                                                                     
    fn read(&self, buf: &mut [u8], addr: A) -> Result<usize, Self::E>;

                                                                          
       
                
       
                                                                                                    
                                                           
    fn write_slice(&self, buf: &[u8], addr: A) -> Result<(), Self::E>;

                                                                        
       
                
       
                                                                                                  
                                                           
    fn read_slice(&self, buf: &mut [u8], addr: A) -> Result<(), Self::E>;

                                                      
       
                
       
                                                                        
    fn write_obj<T: ByteValued>(&self, val: T, addr: A) -> Result<(), Self::E> {
        self.write_slice(val.as_slice(), addr)
    }

                                                     
       
                                                                                     
                                                                                              
                              
       
                
       
                                                                         
    fn read_obj<T: ByteValued>(&self, addr: A) -> Result<T, Self::E> {
        let mut result: T = Default::default();
        self.read_slice(result.as_mut_slice(), addr).map(|_| result)
    }

                                                                                              
       
                                                               
       
                   
                                                 
                                                     
                                                                     
    fn read_from<F>(&self, addr: A, src: &mut F, count: usize) -> Result<usize, Self::E>
    where
        F: Read;

                                                                                                
       
                
       
                                                                                                
                                                           
       
                   
                                                 
                                                     
                                                                             
    fn read_exact_from<F>(&self, addr: A, src: &mut F, count: usize) -> Result<(), Self::E>
    where
        F: Read;

                                                                                                 
       
                                                            
       
                   
                                                   
                                                   
                                                                   
    fn write_to<F>(&self, addr: A, dst: &mut F, count: usize) -> Result<usize, Self::E>
    where
        F: Write;

                                                                                                
       
                
       
                                                                                                
                                                           
       
                   
                                                   
                                                   
                                                                           
    fn write_all_to<F>(&self, addr: A, dst: &mut F, count: usize) -> Result<(), Self::E>
    where
        F: Write;

                                                          
    fn store<T: AtomicAccess>(&self, val: T, addr: A, order: Ordering) -> Result<(), Self::E>;

                                                           
    fn load<T: AtomicAccess>(&self, addr: A, order: Ordering) -> Result<T, Self::E>;
}

            
                      
                                                 
                 

                           
                        
                           

                                                                                         
                        
                                                                  
         
                
                    
                    
     
                         

                                                                       
                                                       
                                                                         

                                                                     
                                                                    
     

                                  
         
                                                    
     
                                 
                       
                                                              
                     
          
         
                                                                            
             
                                                    
                                                                    
                                                                            
                                                         
                                                             
             
         
                                                         
                                    
                                             
                                                       
             
                                         
                                                                    
                                                                        
                 
             
         
                                        
         
                                                    
                                                            
         
     

           
                           
                                       
                                        
                                        
                                        
                                         
                                          
                                       
                                        
                                        
                                        
                                         
                                          
     

                                                    

                                   
                                                            
     

                             
                              
                                
                                                                        
             
         

                                                                                    
                                                              
                               
             

                  
         
     

                                              
                    

                                                                       
                            
         

                                                                          
                            
         

                                                                               
                                               

                                                            
                                                                   

                  
         

                                                                                  
                                               

                                                    
                                                                    

                  
         

                                                                                       
             
                    
         
                            
         

                                                                                          
             
                    
         
                            
         

                                                                                      
             
                     
         
                            
         

                                                                                       
             
                     
         
                            
         

                                  
                  
                    
                         
                             
                                  
                            
         

                                                                                               
                            
         
     

           
                     
                                              

                                                           
                                                                     

                     
                                                                
                       
                                                                           
     

              
                                   
              
               
               
     

                                   

           
                            
                                                  
                                          
                                   
                           
                                     
     
 
