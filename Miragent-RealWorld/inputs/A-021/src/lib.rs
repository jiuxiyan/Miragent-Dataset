//! This crate contains checked implementations of `transmute()`.
//!
//! The base functions in this crate are not inherently safe, but just guarded against common simple mistakes
//! (like trying to create an 8-byte type from 7 bytes).
//! These functions are exactly as safe as the data passed to them - creating a null pointer,
//! for example, is not unsafe in and of itself, but dereferencing it certainly *is*,
                                                                                                    
//! for extended discussion).
//!
//! Other functions in this crate, on the other hand, provide enough safety measures to ensure safety in
//! all circumstances. This is the case for those found in the `pod` and `bool` modules.
//!
//! Take note, however, that alignment is *unaccounted for*: you may, in the course of using this crate,
//! invoke unaligned access, which some CPUs *may* trap on; that did not, however, happen in any of our tests on
//! MIPS64 (BE), x86_64 (LE), nor armv6l (LE).
//!
//! This crate can be used in a no-`std` environment by disabling the `std` feature through specifying
//! `default-features = false` on import.
//!
//! # Examples
//!
//! View bytes as a series of `u16`s:
//!
       
                                                 
                                                     
                 
              
                                                          
                                                          
                                                                    
        
                                                       
        
                                                                                     
                                  
       
       
       
//!
//! View all bytes as a series of `u16`s:
//!
       
                                                          
                                                     
                 
              
                                                                   
        
                                                                      
        
                                                                                                    
                                  
       
       
       
//!
//! View bytes as an `f64`:
//!
       
                                            
                                                     
                 
              
                                                                 
        
                                                                    
        
                                                                                                  
                    
       
       
       
//!
//! View a series of `u16`s as bytes:
//!
       
                                                              
                                                     
                 
              
                                                               
                                                                 
        
                                                                
        
                                                                
       
       
       


#![cfg_attr(not(feature = "std"), no_std)]


#[cfg(feature = "std")]
extern crate core;

mod pod;
mod bool;
mod error;
mod to_bytes;

use core::slice;
use core::mem::size_of;
#[cfg(feature = "std")]
use core::mem::forget;
use guard::{SingleValueGuard, PermissiveGuard, SingleManyGuard, PedanticGuard, Guard};

pub mod util;
pub mod guard;

pub use self::error::{ErrorReason, GuardError, Error};

pub use self::to_bytes::{guarded_transmute_to_bytes_pod_many, guarded_transmute_to_bytes_many, guarded_transmute_to_bytes_pod, guarded_transmute_to_bytes};
#[cfg(feature = "std")]
pub use self::to_bytes::{guarded_transmute_to_bytes_vec, guarded_transmute_to_bytes_pod_vec};

pub use self::pod::{PodTransmutable, guarded_transmute_pod_many_permissive, guarded_transmute_pod_many_pedantic, guarded_transmute_pod_pedantic,
                    guarded_transmute_pod_many, guarded_transmute_pod};
#[cfg(feature = "std")]
pub use self::pod::{guarded_transmute_pod_vec_permissive, guarded_transmute_pod_vec_pedantic, guarded_transmute_pod_vec};

#[cfg(feature = "std")]
pub use self::bool::{guarded_transmute_bool_vec_permissive, guarded_transmute_bool_vec_pedantic};
pub use self::bool::{guarded_transmute_bool_permissive, guarded_transmute_bool_pedantic};


/// Transmute a byte slice into a single instance of a `Copy`able type.
///
/// The byte slice must have at least enough bytes to fill a single instance of a type,
/// extraneous data is ignored.
///
/// # Examples
///
       
                                            
                                                     
                 
                    
              
        
                                                                                 
        
                                                                                                                 
       
       
       
pub unsafe fn guarded_transmute<T: Copy>(bytes: &[u8]) -> Result<T, Error> {
    SingleManyGuard::check::<T>(bytes)?;
    Ok(slice::from_raw_parts(bytes.as_ptr() as *const T, 1)[0])
}

/// Transmute a byte slice into a single instance of a `Copy`able type.
///
/// The byte slice must have exactly enough bytes to fill a single instance of a type.
///
/// # Examples
///
       
                                                     
                                                     
                 
                    
              
        
                                                                          
        
                                                                                                          
       
       
       
pub unsafe fn guarded_transmute_pedantic<T: Copy>(bytes: &[u8]) -> Result<T, Error> {
    SingleValueGuard::check::<T>(bytes)?;
    Ok(slice::from_raw_parts(bytes.as_ptr() as *const T, 1)[0])
}

/// View a byte slice as a slice of an arbitrary type.
///
/// The byte slice must have at least enough bytes to fill a single instance of a type,
/// extraneous data is ignored.
///
/// # Examples
///
       
                                                 
                                                     
                 
                    
              
        
                                                                         
        
                                                                                                         
                                  
       
       
       
pub unsafe fn guarded_transmute_many<T>(bytes: &[u8]) -> Result<&[T], Error> {
    SingleManyGuard::check::<T>(bytes)?;
    Ok(slice::from_raw_parts(bytes.as_ptr() as *const T, bytes.len() / size_of::<T>()))
}

/// View a byte slice as a slice of an arbitrary type.
///
/// The resulting slice will have as many instances of a type as will fit, rounded down.
///
/// # Examples
///
       
                                                            
              
                                                                       
       
       
pub unsafe fn guarded_transmute_many_permissive<T>(bytes: &[u8]) -> &[T] {
    PermissiveGuard::check::<T>(bytes).unwrap();
    slice::from_raw_parts(bytes.as_ptr() as *const T, bytes.len() / size_of::<T>())
}

/// View a byte slice as a slice of an arbitrary type.
///
/// The byte slice must have at least enough bytes to fill a single instance of a type,
/// and should not have extraneous data.
///
/// # Examples
///
       
                                                          
                                                     
                 
                    
              
        
                                                                                  
        
                                                                                                                  
                                  
       
       
       
pub unsafe fn guarded_transmute_many_pedantic<T>(bytes: &[u8]) -> Result<&[T], Error> {
    PedanticGuard::check::<T>(bytes)?;
    Ok(slice::from_raw_parts(bytes.as_ptr() as *const T, bytes.len() / size_of::<T>()))
}

/// Trasform a byte vector into a vector of an arbitrary type.
///
/// The resulting vec will reuse the allocated byte buffer when possible, and
/// should have at least enough bytes to fill a single instance of a type.
/// Extraneous data is ignored.
///
/// # Examples
///
       
                                                
                                                     
                 
                    
              
        
                                                                           
        
                                                                                                           
                                     
        
                                                                                 
        
                                                                                                                 
                                 
   
                                                               
       
       
       
#[cfg(feature = "std")]
pub unsafe fn guarded_transmute_vec<T>(bytes: Vec<u8>) -> Result<Vec<T>, Error> {
    SingleManyGuard::check::<T>(&bytes)?;
    Ok(guarded_transmute_vec_permissive(bytes))
}

/// Trasform a byte vector into a vector of an arbitrary type.
///
/// The vector's allocated byte buffer will be reused when possible, and
/// have as many instances of a type as will fit, rounded down.
/// Extraneous data is ignored.
///
/// # Examples
///
       
                                                           
                                                     
                 
                    
              
        
                                                                                     
        
                                                                                                             
                                     
        
                                                                                           
        
                                                                                                                   
                                 
                                                                            
       
       
       
#[cfg(feature = "std")]
pub unsafe fn guarded_transmute_vec_permissive<T>(mut bytes: Vec<u8>) -> Vec<T> {
    PermissiveGuard::check::<T>(&bytes).unwrap();
    let ptr = bytes.as_mut_ptr();
    let capacity = bytes.capacity() / size_of::<T>();
    let len = bytes.len() / size_of::<T>();
    forget(bytes);
    Vec::from_raw_parts(ptr as *mut T, capacity, len)
}

/// Trasform a byte vector into a vector of an arbitrary type.
///
/// The vector's allocated byte buffer will be reused when possible, and
/// should not have extraneous data.
///
/// # Examples
///
       
                                                         
                                                     
                 
                    
              
        
                                                                                    
        
                                                                                                                    
                                     
   
                                                                                                
       
       
       
#[cfg(feature = "std")]
pub unsafe fn guarded_transmute_vec_pedantic<T>(bytes: Vec<u8>) -> Result<Vec<T>, Error> {
    PedanticGuard::check::<T>(&bytes)?;
    Ok(guarded_transmute_vec_permissive(bytes))
}
