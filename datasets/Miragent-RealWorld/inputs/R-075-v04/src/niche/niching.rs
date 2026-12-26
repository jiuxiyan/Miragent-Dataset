//! [`Niching`] implementors for [`NicheInto`].
//!
//! [`NicheInto`]: crate::with::NicheInto

use crate::Place;

/// A type that can be used to niche a value with [`NicheInto`].
///
/// # Example
///
       
               
                                                                         
                                            
      
   
                                                    
                    
   
                                            
                                                                 
                                                
                                       
         
   
                                                    
                                             
                                                  
         
     
   
                      
                  
                           
     
   
                                 
                   
                                           
                           
     
   
                                                    
                                                        
                                                                      
   
                             
                                                            
   
                                         
                                                                     
                                                            
                                                 
                                                            
                                                 
              
       
///
/// [`NicheInto`]: crate::with::NicheInto
pub trait Niching<T> {
    /// Returns whether the given value has been niched.
    ///
    /// While `niched` is guaranteed to point to bytes which are all valid to
    /// read, the value it points to is not guaranteed to be a valid instance of
    /// `T`.
    ///
    /// # Safety
    ///
    /// `niched` must be non-null, properly-aligned, and safe for reads. It does
    /// not have to point to a valid `T`.
    unsafe fn is_niched(niched: *const T) -> bool;

    /// Writes data to `out` indicating that a `T` is niched.
    fn resolve_niched(out: Place<T>);
}

/// Trait to allow `NichedOption<Self, N1>` to be niched further by `N2`.
///
/// # Safety
///
/// Implementors must ensure that the memory regions within `Self` that are used
/// for [`Niching`] impls of `N1` and `N2` are mutually exclusive.
pub unsafe trait SharedNiching<N1, N2> {}

/// Default [`Niching`] for various types.
///
/// Also serves as with-wrapper by being shorthand for
/// `NicheInto<DefaultNiche>`.
pub struct DefaultNiche;

/// [`Niching`] for zero-niched values.
pub struct Zero;

/// [`Niching`] for NaN-niched values.
pub struct NaN;

/// [`Niching`] for null-pointer-niched values.
pub struct Null;

/// [`Niching`] for booleans.
pub struct Bool;
