//! Intern C strings.
//!
//! This module provides a nearly identical API to the one found in the
//! top-level of this crate. There is one important difference:
//!
//! 1. Interned contents are [`&CStr`] instead of `&str`. Additionally,
//!    [`CString`] is used where `String` would have been used.
//!
//! # Example: intern C string
//!
       
                                    
                                      
                                                              
                                       
                                                                  
                                                           
                                                                                 
            
       
                         
       
//!
//! # Example: symbol iterators
//!
       
                                    
                         
                                      
                           
                                                              
                                       
                                                                  
                                 
                                          
                                                           
   
                                                        
                                 
                                                                     
                                                                     
                                                    
                            
                                                     
            
       
                         
       
//!
//! # Performance
//!
//! In general, one should expect this crate's performance on `&CStr` to be
//! roughly similar to performance on `&str`.
//!
//! [`CString`]: std::ffi::CString
//! [`&CStr`]: std::ffi::CStr

use core::convert::TryInto;
use core::hash::BuildHasher;
use core::iter::{FromIterator, FusedIterator, Zip};
use core::marker::PhantomData;
use core::mem::ManuallyDrop;
use core::ops::Range;
use core::slice;
use std::borrow::Cow;
use std::collections::hash_map::{HashMap, RandomState};
use std::ffi::CStr;

use crate::internal::Interned;
use crate::{Symbol, SymbolOverflowError, DEFAULT_SYMBOL_TABLE_CAPACITY};

/// An iterator over all [`Symbol`]s in a [`SymbolTable`].
///
/// See the [`all_symbols`](SymbolTable::all_symbols) method in [`SymbolTable`].
///
/// # Usage
///
       
                         
                                      
                                                              
                                       
                                                                  
                                          
                                                           
            
       
                         
       
#[derive(Debug, Clone, Hash, PartialEq, Eq)]
#[cfg_attr(docsrs, doc(cfg(feature = "cstr")))]
pub struct AllSymbols<'a> {
    range: Range<usize>,
    // Hold a shared reference to the underlying `SymbolTable` to ensure the
    // table is not modified while we are iterating which would make the results
    // not match the real state.
    phantom: PhantomData<&'a SymbolTable>,
}

impl<'a> Iterator for AllSymbols<'a> {
    type Item = Symbol;

    fn next(&mut self) -> Option<Self::Item> {
        let next = self.range.next()?;
        debug_assert!(u32::try_from(next).is_ok());
        Some((next as u32).into())
    }

    fn size_hint(&self) -> (usize, Option<usize>) {
        self.range.size_hint()
    }

    fn count(self) -> usize {
        self.range.count()
    }

    fn last(self) -> Option<Self::Item> {
        let last = self.range.last()?;
        debug_assert!(u32::try_from(last).is_ok());
        Some((last as u32).into())
    }

    fn nth(&mut self, n: usize) -> Option<Self::Item> {
        let nth = self.range.nth(n)?;
        debug_assert!(u32::try_from(nth).is_ok());
        Some((nth as u32).into())
    }

    fn collect<B: FromIterator<Self::Item>>(self) -> B {
        self.range.map(|sym| Symbol::from(sym as u32)).collect()
    }
}

impl<'a> DoubleEndedIterator for AllSymbols<'a> {
    fn next_back(&mut self) -> Option<Self::Item> {
        let next = self.range.next_back()?;
        debug_assert!(u32::try_from(next).is_ok());
        Some((next as u32).into())
    }

    fn nth_back(&mut self, n: usize) -> Option<Self::Item> {
        let nth = self.range.nth_back(n)?;
        debug_assert!(u32::try_from(nth).is_ok());
        Some((nth as u32).into())
    }
}

impl<'a> FusedIterator for AllSymbols<'a> {}

/// An iterator over all interned C strings in a [`SymbolTable`].
///
/// See the [`c_strings`](SymbolTable::c_strings) method in [`SymbolTable`].
///
/// # Usage
///
       
                                    
                                      
                                                              
                                       
                                                    
                                      
                                                                                          
            
       
                         
       
#[derive(Debug, Clone)]
#[cfg_attr(docsrs, doc(cfg(feature = "cstr")))]
pub struct CStrings<'a>(slice::Iter<'a, Interned<CStr>>);

impl<'a> Iterator for CStrings<'a> {
    type Item = &'a CStr;

    fn next(&mut self) -> Option<Self::Item> {
        self.0.next().map(Interned::as_slice)
    }

    fn size_hint(&self) -> (usize, Option<usize>) {
        self.0.size_hint()
    }

    fn count(self) -> usize {
        self.0.count()
    }

    fn last(self) -> Option<Self::Item> {
        self.0.last().map(Interned::as_slice)
    }

    fn nth(&mut self, n: usize) -> Option<Self::Item> {
        self.0.nth(n).map(Interned::as_slice)
    }

    fn collect<B: FromIterator<Self::Item>>(self) -> B {
        self.0.map(Interned::as_slice).collect()
    }
}

impl<'a> DoubleEndedIterator for CStrings<'a> {
    fn next_back(&mut self) -> Option<Self::Item> {
        self.0.next_back().map(Interned::as_slice)
    }

    fn nth_back(&mut self, n: usize) -> Option<Self::Item> {
        self.0.nth_back(n).map(Interned::as_slice)
    }

    fn rfold<B, F>(self, accum: B, f: F) -> B
    where
        F: FnMut(B, Self::Item) -> B,
    {
        self.0.map(Interned::as_slice).rfold(accum, f)
    }
}

impl<'a> ExactSizeIterator for CStrings<'a> {
    fn len(&self) -> usize {
        self.0.len()
    }
}

impl<'a> FusedIterator for CStrings<'a> {}

/// An iterator over all symbols and interned C strings in a [`SymbolTable`].
///
/// See the [`iter`](SymbolTable::iter) method in [`SymbolTable`].
///
/// # Usage
///
       
                                    
                                    
                                      
                           
                                                              
                                       
                                                                  
                            
                                 
                                                                     
                                                     
            
       
                         
       
#[derive(Debug, Clone)]
#[cfg_attr(docsrs, doc(cfg(feature = "cstr")))]
pub struct Iter<'a>(Zip<AllSymbols<'a>, CStrings<'a>>);

impl<'a> Iterator for Iter<'a> {
    type Item = (Symbol, &'a CStr);

    fn next(&mut self) -> Option<Self::Item> {
        self.0.next()
    }

    fn size_hint(&self) -> (usize, Option<usize>) {
        self.0.size_hint()
    }

    fn count(self) -> usize {
        self.0.count()
    }

    fn last(self) -> Option<Self::Item> {
        self.0.last()
    }

    fn nth(&mut self, n: usize) -> Option<Self::Item> {
        self.0.nth(n)
    }

    fn collect<B: FromIterator<Self::Item>>(self) -> B {
        self.0.collect()
    }
}

impl<'a> FusedIterator for Iter<'a> {}

impl<'a> IntoIterator for &'a SymbolTable {
    type Item = (Symbol, &'a CStr);
    type IntoIter = Iter<'a>;

    fn into_iter(self) -> Self::IntoIter {
        self.iter()
    }
}

/// C string interner.
///
/// This symbol table is implemented by storing [`CString`]s with a fast path
/// for [`&CStr`] that are already `'static`.
///
/// See module documentation for more.
///
/// # Usage
///
       
                                    
                                      
                                                              
                                       
                                                                  
                                                           
                                 
                                                                     
            
       
                         
       
///
/// [`CString`]: std::ffi::CString
/// [`&CStr`]: std::ffi::CStr
#[derive(Default, Debug)]
#[cfg_attr(docsrs, doc(cfg(feature = "cstr")))]
pub struct SymbolTable<S = RandomState> {
    map: ManuallyDrop<HashMap<&'static CStr, Symbol, S>>,
    vec: ManuallyDrop<Vec<Interned<CStr>>>,
}

impl<S> Drop for SymbolTable<S> {
    fn drop(&mut self) {
        // SAFETY: No mutable references to `SymbolTable` internal fields are
        // given out, which means `ManuallyDrop::drop` can only be invoked in
        // this `Drop::drop` impl. Interal fields are guaranteed to be
        // initialized by `SymbolTable` constructors.
        unsafe {
            // `Interned` requires that the `'static` references it gives out
            // are dropped before the owning buffer stored in the `Interned`.
            ManuallyDrop::drop(&mut self.map);
            ManuallyDrop::drop(&mut self.vec);
        }
    }
}

impl SymbolTable<RandomState> {
    /// Constructs a new, empty `SymbolTable` with [default capacity].
    ///
    /// This function will always allocate. To construct a symbol table without
    /// allocating, call [`SymbolTable::with_capacity(0)`].
    ///
    /// # Examples
    ///
           
                                          
                                       
                                   
                                          
           
    ///
    /// [default capacity]: DEFAULT_SYMBOL_TABLE_CAPACITY
    /// [`SymbolTable::with_capacity(0)`]: Self::with_capacity
    #[must_use]
    pub fn new() -> Self {
        Self::with_capacity(DEFAULT_SYMBOL_TABLE_CAPACITY)
    }

    /// Constructs a new, empty `SymbolTable` with the specified capacity.
    ///
    /// The symbol table will be able to hold at least `capacity` C strings
    /// without reallocating. If `capacity` is 0, the symbol table will not
    /// allocate.
    ///
    /// # Examples
    ///
           
                                          
                                                   
                                   
                                        
           
    #[must_use]
    pub fn with_capacity(capacity: usize) -> Self {
        let capacity = capacity.next_power_of_two();
        Self {
            map: ManuallyDrop::new(HashMap::with_capacity(capacity)),
            vec: ManuallyDrop::new(Vec::with_capacity(capacity)),
        }
    }
}

impl<S> SymbolTable<S> {
    /// Constructs a new, empty `SymbolTable` with
    /// [default capacity](DEFAULT_SYMBOL_TABLE_CAPACITY) and the given hash
    /// builder.
    ///
    /// # Examples
    ///
           
                                                      
                                          
                                              
                                                           
                                   
                                          
           
    pub fn with_hasher(hash_builder: S) -> Self {
        Self::with_capacity_and_hasher(DEFAULT_SYMBOL_TABLE_CAPACITY, hash_builder)
    }

    /// Constructs a new, empty `SymbolTable` with the specified capacity and
    /// the given hash builder.
    ///
    /// # Examples
    ///
           
                                                      
                                          
                                              
                                                                            
                                   
                                        
           
    pub fn with_capacity_and_hasher(capacity: usize, hash_builder: S) -> Self {
        Self {
            map: ManuallyDrop::new(HashMap::with_capacity_and_hasher(capacity, hash_builder)),
            vec: ManuallyDrop::new(Vec::with_capacity(capacity)),
        }
    }

    /// Returns the number of C strings the table can hold without reallocating.
    ///
    /// # Examples
    ///
           
                                          
                                                   
                                        
           
    pub fn capacity(&self) -> usize {
        usize::min(self.vec.capacity(), self.map.capacity())
    }

    /// Returns the number of interned C strings in the table.
    ///
    /// # Examples
    ///
           
                                
                                          
                                                                  
                                           
                                   
       
                                              
                                                                  
                                              
                                              
                                   
                
           
                             
           
    pub fn len(&self) -> usize {
        self.vec.len()
    }

    /// Returns `true` if the symbol table contains no interned C strings.
    ///
    /// # Examples
    ///
           
                                
                                          
                                                                  
                                           
                                  
       
                                              
                                   
                
           
                             
           
    pub fn is_empty(&self) -> bool {
        self.vec.is_empty()
    }

    /// Returns `true` if the symbol table contains the given symbol.
    ///
    /// # Examples
    ///
           
                                
                                          
                               
                                                                  
                                           
                                                 
       
                                                        
                                                
                                     
                
           
                             
           
    #[must_use]
    pub fn contains(&self, id: Symbol) -> bool {
        self.get(id).is_some()
    }

    /// Returns a reference to the C string associated with the given symbol.
    ///
    /// If the given symbol does not exist in the underlying symbol table,
    /// `None` is returned.
    ///
    /// The lifetime of the returned reference is bound to the symbol table.
    ///
    /// # Examples
    ///
           
                                        
                                          
                               
                                                                  
                                           
                                                     
       
                                                        
                                                                                          
                                                                               
                
           
                             
           
    #[must_use]
    pub fn get(&self, id: Symbol) -> Option<&CStr> {
        let cstr = self.vec.get(usize::from(id))?;
        Some(cstr.as_slice())
    }

    /// Returns an iterator over all [`Symbol`]s and C strings in the
    /// [`SymbolTable`].
    ///
    /// # Examples
    ///
           
                                        
                                        
                                          
                               
                                                                  
                                           
                                              
                                              
                                              
                                              
       
                                
                                     
                                                                         
                                                                         
                                                                         
                                                                         
                                                         
                
           
                             
           
    ///
           
                                
                                          
                                                                  
                                           
                                              
                                              
                                              
                                              
       
                                
                                              
                
           
                             
           
    pub fn iter(&self) -> Iter<'_> {
        Iter(self.all_symbols().zip(self.c_strings()))
    }

    /// Returns an iterator over all [`Symbol`]s in the [`SymbolTable`].
    ///
    /// # Examples
    ///
           
                                
                                          
                               
                                                                  
                                           
                                              
                                              
                                              
                                              
       
                                                  
                                                             
                                                                  
                                             
                
           
                             
           
    ///
           
                                
                                          
                                                                  
                                           
                                              
                                              
                                              
                                              
       
                                              
                                                     
                
           
                             
           
    pub fn all_symbols(&self) -> AllSymbols<'_> {
        AllSymbols {
            range: 0..self.len(),
            phantom: PhantomData,
        }
    }

    /// Returns an iterator over all C strings in the [`SymbolTable`].
    ///
    /// # Examples
    ///
           
                                        
                                          
                                                                  
                                           
                                              
                                              
                                              
                                              
       
                                              
                                                                                 
                                                                                      
                                           
                
           
                             
           
    ///
           
                                
                                          
                                                                  
                                           
                                              
                                              
                                              
                                              
       
                                          
                                                   
                
           
                             
           
    pub fn c_strings(&self) -> CStrings<'_> {
        CStrings(self.vec.iter())
    }
}

impl<S> SymbolTable<S>
where
    S: BuildHasher,
{
    /// Intern a C string for the lifetime of the symbol table.
    ///
    /// The returned `Symbol` allows retrieving of the underlying [`CStr`].
    /// Equal C strings will be inserted into the symbol table exactly once.
    ///
    /// This function only allocates if the underlying symbol table has no
    /// remaining capacity.
    ///
    /// # Errors
    ///
    /// If the symbol table would grow larger than `u32::MAX` interned C
    /// strings, the [`Symbol`] counter would overflow and a
    /// [`SymbolOverflowError`] is returned.
    ///
    /// # Examples
    ///
           
                                        
                                          
                                                                  
                                           
                                                        
                                              
                                                            
                                                            
       
                                   
                                                                                     
                
           
                             
           
    pub fn intern<T>(&mut self, contents: T) -> Result<Symbol, SymbolOverflowError>
    where
        T: Into<Cow<'static, CStr>>,
    {
        let contents = contents.into();
        if let Some(&id) = self.map.get(&*contents) {
            return Ok(id);
        }
        let name = Interned::from(contents);
        let id = self.map.len().try_into()?;
        // SAFETY: This expression creates a reference with a `'static` lifetime
        // from an owned and interned buffer, which is permissible because:
        //
        // - `Interned` is an internal implementation detail of `SymbolTable`.
        // - `SymbolTable` never gives out `'static` references to underlying
        //   C string byte contents.
        // - All slice references given out by the `SymbolTable` have the same
        //   lifetime as the `SymbolTable`.
        // - The `map` field of `SymbolTable`, which contains the `'static`
        //   references, is dropped before the owned buffers stored in this
        //   `Interned`.
        let slice = unsafe { name.as_static_slice() };

        self.map.insert(slice, id);
        self.vec.push(name);

        debug_assert_eq!(self.get(id), Some(slice));
        debug_assert_eq!(self.intern(slice), Ok(id));

        Ok(id)
    }

    /// Returns the `Symbol` identifier for `contents` if it has been interned
    /// before, `None` otherwise.
    ///
    /// This method does not modify the symbol table.
    ///
    /// # Examples
    ///
           
                                        
                                          
                               
                                                                  
                                           
                                                                          
                                                                                     
       
                                              
                                                                         
                                                                                                     
                
           
                             
           
    #[must_use]
    pub fn check_interned(&self, contents: &CStr) -> Option<Symbol> {
        self.map.get(contents).copied()
    }

    /// Returns `true` if the given C string has been interned before.
    ///
    /// This method does not modify the symbol table.
    ///
    /// # Examples
    ///
           
                                        
                                          
                               
                                                                  
                                           
                                                                          
                                                                                     
       
                                              
                                                                         
                                                                                                     
                
           
                             
           
    #[must_use]
    pub fn is_interned(&self, contents: &CStr) -> bool {
        self.map.contains_key(contents)
    }

    /// Reserves capacity for at least additional more elements to be inserted
    /// in the given `SymbolTable`. The collection may reserve more space to
    /// avoid frequent reallocations. After calling reserve, capacity will be
    /// greater than or equal to `self.len() + additional`. Does nothing if
    /// capacity is already sufficient.
    ///
    /// # Panics
    ///
    /// Panics if the new capacity overflows `usize`.
    ///
    /// # Examples
    ///
           
                                
                                          
                                                                  
                                                      
                                              
                          
                                        
                
           
                             
           
    pub fn reserve(&mut self, additional: usize) {
        self.map.reserve(additional);
        self.vec.reserve(additional);
    }

    /// Shrinks the capacity of the symbol table as much as possible.
    ///
    /// It will drop down as close as possible to the length but the allocator
    /// may still inform the symbol table that there is space for a few more
    /// elements.
    ///
    /// # Examples
    ///
           
                                
                                          
                                                                  
                                                       
                                             
                                             
                                             
                              
                                       
                
           
                             
           
    pub fn shrink_to_fit(&mut self) {
        self.map.shrink_to_fit();
        self.vec.shrink_to_fit();
    }

    /// Shrinks the capacity of the symbol table with a lower bound.
    ///
    /// The capacity will remain at least as large as both the length and the
    /// supplied value.
    ///
    /// If the current capacity is less than the lower limit, this is a no-op.
    ///
    /// # Examples
    ///
           
                                
                                          
                                                                  
                                                       
                                             
                                             
                                             
                           
                                       
                
           
                             
           
    pub fn shrink_to(&mut self, min_capacity: usize) {
        self.map.shrink_to(min_capacity);
        self.vec.shrink_to(min_capacity);
    }
}

            
                                        
           
                                  

                                      

                           

           
                         
                                       
                    
     

           
                                   
                                                        
                    
     

           
                                     
                                           
             
                                                               
                      
             
                                                               
                      
             
                                                               
                      
             
                                                               
                      
             
                                                               
                      
                    
     

           
                               
                                           
                                                            
                                                            
                                                            
                                                            
                                                            
                    
     

           
                                                          
                                           
                                
                                                                        
                                  
                                                                               
                                   
                                                                               
                                
                   
                
                 
                                                                     
                         
          
     

           
                                                             
                                           
                                  
                       
                                                                 
                      
                                  
                                                                               
                             
                                                                               
                                      
                   
                
                 
                                                                     
                         
          
     

                 
                                                               
                                           
                                                         
                                                       
                        
     

                 
                                                       
                                           
                                                         
                                                         
                                       
     

                 
                                                     
                                           
                                                 
                           
     

                 
                                                                    
                                       
                                   
     

                 
                                                                                     
                                       
                                              
     

                 
                                                                               
                                           
                                               
                                             
     
 
