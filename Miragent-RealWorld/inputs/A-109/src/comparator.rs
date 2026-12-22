//! Comparators for ordered skip list variants.
//!
//! Ordered skip list types ([`OrderedSkipList`], [`SkipSet`], and
//! [`SkipMap`]) need a total ordering on their elements. Rather than
//! imposing a blanket `T: Ord` bound on the struct, they accept a
//! *comparator* type parameter `C: Comparator<T>`. This allows:
//!
//! - Using the natural `Ord` ordering via the zero-sized [`OrdComparator`].
//! - Supplying a custom comparison function via [`FnComparator`].
//! - (With the `partial-ord` feature) using a `PartialOrd` ordering that
//!   panics when elements are incomparable via [`PartialOrdComparator`].
//!
//! # Ordering contract
//!
//! Any `Comparator<T>` implementation **must** define a strict total order:
//!
//! - **Totality**: `compare(a, b)` always returns one of `Less`, `Equal`,
//!   `Greater`.
//! - **Antisymmetry**: `compare(a, b) == Greater` iff `compare(b, a) ==
//!   Less`; `compare(a, b) == Equal` implies `compare(b, a) == Equal`.
//! - **Transitivity**: `compare(a, b) != Greater && compare(b, c) !=
//!   Greater` implies `compare(a, c) != Greater`.
//!
//! Violating these properties can cause incorrect behaviour up to and
//! including memory unsafety in the ordered skip list variants.
//!
//! [`OrderedSkipList`]: crate::ordered_skip_list::OrderedSkipList
//! [`SkipSet`]: crate::skip_set::SkipSet
//! [`SkipMap`]: crate::skip_map::SkipMap

#![expect(
    clippy::module_name_repetitions,
    reason = "type names intentionally include `Comparator` to avoid clashing \
        with the core types."
)]

use core::{borrow::Borrow, cmp::Ordering, fmt};

/// A comparator defines a total order over values of type `T`.
///
/// Implementations must satisfy the ordering contract described in the
/// [module documentation][crate::comparator].
///
/// # Examples
///
/// Implementing a custom comparator that orders strings by length:
///
           
                                           
                            
   
                    
   
                                       
                                                         
                                 
         
     
   
                                                                
                                                                
                                                                   
       
pub trait Comparator<T: ?Sized> {
    /// Compare `a` to `b`, returning the ordering of `a` relative to `b`.
    #[must_use]
    fn compare(&self, a: &T, b: &T) -> Ordering;
}

// MARK: OrdComparator

/// A comparator that delegates to the type's [`Ord`] implementation.
///
/// This is the default comparator used by [`OrderedSkipList::new`],
/// [`SkipSet::new`], and [`SkipMap::new`]. It requires `T: Ord`.
///
/// # Examples
///
           
                                                          
                            
   
                                       
                                                    
                                                     
                                                       
       
///
/// [`OrderedSkipList::new`]: crate::ordered_skip_list::OrderedSkipList::new
/// [`SkipSet::new`]: crate::skip_set::SkipSet::new
/// [`SkipMap::new`]: crate::skip_map::SkipMap::new
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
#[non_exhaustive]
pub struct OrdComparator;

impl<T: Ord> Comparator<T> for OrdComparator {
    #[inline]
    fn compare(&self, a: &T, b: &T) -> Ordering {
        a.cmp(b)
    }
}

// MARK: ComparatorKey

/// Extension of [`Comparator<T>`] that enables borrowed-key lookup.
///
/// The standard [`Comparator<T>`] trait requires both arguments to be `&T`.
/// `ComparatorKey<T, Q>` allows comparing a stored `T` against a borrowed key
/// of a (potentially different) type `Q`, enabling patterns like looking up a
/// `String` key in a map using only a `&str`.
///
/// # Blanket implementation
///
/// [`OrdComparator`] implements `ComparatorKey<T, Q>` for any `T: Borrow<Q>`
/// and `Q: Ord + ?Sized`, mirroring the approach used by `std::collections::BTreeMap`.
///
/// # Custom comparators
///
/// [`FnComparator`] does not automatically implement this trait. If you use a
/// custom comparator and want to perform borrowed-key lookups, implement
/// `ComparatorKey` for your comparator type.
///
/// # Examples
///
           
                                                             
                            
   
                                       
                                     
                                                                   
                                                                  
       
pub trait ComparatorKey<T, Q: ?Sized>: Comparator<T> {
    /// Compare a stored `T` against a borrowed `Q`.
    ///
    /// The result must be consistent with the full comparison ordering:
    /// `compare_key(a, b.borrow())` must equal `compare(a, b)` whenever
    /// both are meaningful.
    #[must_use]
    fn compare_key(&self, stored: &T, key: &Q) -> Ordering;
}

impl<T, Q> ComparatorKey<T, Q> for OrdComparator
where
    T: Ord + Borrow<Q>,
    Q: Ord + ?Sized,
{
    #[inline]
    fn compare_key(&self, stored: &T, key: &Q) -> Ordering {
        stored.borrow().cmp(key)
    }
}

// MARK: FnComparator

/// A comparator backed by a caller-supplied comparison function.
///
/// Use this when you want a custom ordering without implementing `Ord` on the
/// element type. The wrapped function `F` must satisfy the ordering contract
/// described in the [module documentation][crate::comparator].
///
/// # Examples
///
           
                                                         
                            
   
                                        
                                                        
                                                    
                                                       
       
#[derive(Clone, Copy)]
#[expect(
    clippy::exhaustive_structs,
    reason = "`FnComparator<F>(pub F)` must remain a tuple struct so callers can \
              write `FnComparator(|a, b| …)`; `#[non_exhaustive]` would prevent \
              construction outside this crate"
)]
pub struct FnComparator<F>(pub F);

impl<F> fmt::Debug for FnComparator<F> {
    #[inline]
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.debug_struct("FnComparator").finish_non_exhaustive()
    }
}

impl<T, F: Fn(&T, &T) -> Ordering> Comparator<T> for FnComparator<F> {
    #[inline]
    fn compare(&self, a: &T, b: &T) -> Ordering {
        (self.0)(a, b)
    }
}

impl<T, F: Fn(&T, &T) -> Ordering> ComparatorKey<T, T> for FnComparator<F> {
    #[inline]
    fn compare_key(&self, stored: &T, key: &T) -> Ordering {
        (self.0)(stored, key)
    }
}

// MARK: PartialOrdComparator

/// A comparator that delegates to the type's [`PartialOrd`] implementation,
/// panicking when elements are incomparable (i.e. `partial_cmp` returns
/// `None`).
///
/// Enabled by the `partial-ord` crate feature. Useful for floating-point
/// types when `NaN` values will never be present.
///
/// # Panics
///
/// Panics in [`compare`][Comparator::compare] when `a.partial_cmp(b)`
/// returns `None`.
///
/// # Examples
///
           
                                                                 
                            
   
                                              
                                                            
                                                             
                                                               
       
#[cfg(feature = "partial-ord")]
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
#[non_exhaustive]
pub struct PartialOrdComparator;

#[cfg(feature = "partial-ord")]
impl<T: PartialOrd> ComparatorKey<T, T> for PartialOrdComparator {
    #[inline]
    fn compare_key(&self, stored: &T, key: &T) -> Ordering {
        self.compare(stored, key)
    }
}

#[cfg(feature = "partial-ord")]
impl<T: PartialOrd> Comparator<T> for PartialOrdComparator {
    #[inline]
    #[expect(
        clippy::expect_used,
        reason = "panicking on incomparable values is the documented and intentional \
                  behaviour of `PartialOrdComparator`"
    )]
    fn compare(&self, a: &T, b: &T) -> Ordering {
        a.partial_cmp(b)
            .expect("comparison returned None: values are not comparable")
    }
}

// MARK: Tests

            
           
                            

                                     

                                                         

                    

           
                              
                                                                      
     

           
                               
                                                                         
     

           
                                 
                                                                         
     

           
                                 
                                                                               
     

                   

           
                                      
                                                            
                                                        
                                                         
                                                           
     

           
                                      
                                                            
                                                        
                                                         
                                                           
     

           
                                         
                                                                           
                                                                 
                                                                 
     

                           

                                   
                     
                                

                                         

                                                             

               
                               
                                                                                     
         

               
                                
                       
                                                             
                               
              
         

               
                                  
                       
                                                             
                                 
              
         

               
                                                              
                                     
                                                              
         
     
 
