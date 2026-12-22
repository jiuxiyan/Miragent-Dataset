//! Entry API for [`SkipSet`].
//!
//! [`Entry`] is the return type of [`SkipSet::entry`] and represents either an
//! [`OccupiedEntry`] (an element that compares equal to the probe is already
//! present) or a [`VacantEntry`] (no such element exists).

use core::fmt;

use crate::{
    comparator::{Comparator, ComparatorKey, OrdComparator},
    level_generator::{LevelGenerator, geometric::Geometric},
    skip_set::SkipSet,
};

// MARK: Entry

/// A view into a single entry in a [`SkipSet`], obtained from [`SkipSet::entry`].
///
/// The entry is either occupied (an equal element is already present) or vacant
/// (no equal element exists).
///
/// # Examples
///
           
                                             
   
                                        
                  
   
                        
                                                      
                                                        
     
                        
                                                        
                                           
     
                             
       
#[expect(
    clippy::exhaustive_enums,
    reason = "Entry is intentionally exhaustive with only Occupied and Vacant variants"
)]
pub enum Entry<
    'a,
    T,
    const N: usize = 16,
    C: Comparator<T> = OrdComparator,
    G: LevelGenerator = Geometric,
> {
    /// An occupied entry: an element comparing equal to the probe is present.
    Occupied(OccupiedEntry<'a, T, N, C, G>),
    /// A vacant entry: no element comparing equal to the probe is present.
    Vacant(VacantEntry<'a, T, N, C, G>),
}

// MARK: VacantEntry

/// A view into a vacant entry in a [`SkipSet`].
///
/// Obtained from [`Entry::Vacant`].
///
/// # Examples
///
           
                                             
   
                                        
                                            
                   
     
                              
       
#[non_exhaustive]
pub struct VacantEntry<
    'a,
    T,
    const N: usize = 16,
    C: Comparator<T> = OrdComparator,
    G: LevelGenerator = Geometric,
> {
    /// The set for which this entry is vacant.
    set: &'a mut SkipSet<T, N, C, G>,
    /// The probe value used for comparator-based lookups on this entry.
    value: T,
}

// MARK: OccupiedEntry

/// A view into an occupied entry in a [`SkipSet`].
///
/// Obtained from [`Entry::Occupied`].
///
/// # Examples
///
           
                                             
   
                                        
                  
                                              
                                
     
       
#[non_exhaustive]
pub struct OccupiedEntry<
    'a,
    T,
    const N: usize = 16,
    C: Comparator<T> = OrdComparator,
    G: LevelGenerator = Geometric,
> {
    /// The set for which this entry is occupied.
    set: &'a mut SkipSet<T, N, C, G>,
    /// The probe value used for comparator-based lookups on this entry.
    value: T,
}

// MARK: Entry methods

impl<'a, T, C: Comparator<T>, G: LevelGenerator, const N: usize> Entry<'a, T, N, C, G> {
    /// Returns a shared reference to the probe key, whether occupied or vacant.
    ///
    /// # Examples
    ///
               
                                        
       
                                            
                                           
           
    #[inline]
    #[must_use]
    pub fn key(&self) -> &T {
        match self {
            Self::Occupied(e) => e.key(),
            Self::Vacant(e) => e.key(),
        }
    }

    /// If vacant, inserts the probe key and returns a shared reference to the
    /// element (either newly inserted or already present).
    ///
    /// This operation is `$O(\log n)$` on average.
    ///
    /// # Examples
    ///
               
                                        
       
                                            
                                 
                                                           
                                 
           
    #[inline]
    pub fn or_insert(self) -> &'a T
    where
        C: ComparatorKey<T, T>,
    {
        match self {
            Self::Occupied(e) => e.into_ref(),
            Self::Vacant(VacantEntry { set, value }) => set.inner.get_or_insert(value),
        }
    }

    /// If vacant, calls `f()` to produce the element to insert, then returns a
    /// shared reference to it (or to the already-present element).
    ///
    /// `f` is only called when the entry is vacant.
    ///
    /// This operation is `$O(\log n)$` on average.
    ///
    /// # Examples
    ///
               
                                        
       
                                            
                                          
                                 
           
    #[inline]
    pub fn or_insert_with<F>(self, f: F) -> &'a T
    where
        F: FnOnce() -> T,
        C: ComparatorKey<T, T>,
    {
        match self {
            Self::Occupied(e) => e.into_ref(),
            Self::Vacant(VacantEntry { set, .. }) => set.inner.get_or_insert(f()),
        }
    }

    /// If vacant, inserts `T::default()` and returns a shared reference to the
    /// element.
    ///
    /// This operation is `$O(\log n)$` on average.
    ///
    /// # Examples
    ///
               
                                        
       
                                            
                                  
                                  
           
    #[inline]
    pub fn or_default(self) -> &'a T
    where
        T: Default,
        C: ComparatorKey<T, T>,
    {
        self.or_insert_with(T::default)
    }
}

// MARK: VacantEntry methods

impl<'a, T, C: Comparator<T>, G: LevelGenerator, const N: usize> VacantEntry<'a, T, N, C, G> {
    /// Returns a shared reference to the probe key.
    ///
    /// # Examples
    ///
               
                                                 
       
                                            
                                                
                                    
         
           
    #[inline]
    #[must_use]
    pub fn key(&self) -> &T {
        &self.value
    }

    /// Consumes the entry without inserting, returning the probe key.
    ///
    /// # Examples
    ///
               
                                                 
       
                                            
                                                
                                          
         
                                                        
           
    #[inline]
    #[must_use]
    pub fn into_value(self) -> T {
        self.value
    }

    /// Inserts the probe key into the set and returns a shared reference to it.
    ///
    /// This operation is `$O(\log n)$` on average.
    ///
    /// # Examples
    ///
               
                                                 
       
                                            
                                                
                                       
         
                                  
           
    #[inline]
    pub fn insert(self) -> &'a T {
        self.set.inner.get_or_insert(self.value)
    }
}

// MARK: OccupiedEntry methods

#[expect(
    clippy::expect_used,
    clippy::missing_panics_doc,
    reason = "OccupiedEntry invariant: the element is present in the set; \
              the expect fires only on internal invariant violation"
)]
impl<'a, T, C: Comparator<T>, G: LevelGenerator, const N: usize> OccupiedEntry<'a, T, N, C, G> {
    /// Returns a shared reference to the probe key.
    ///
    /// # Examples
    ///
               
                                                 
       
                                            
                      
                                                  
                                    
         
           
    #[inline]
    #[must_use]
    pub fn key(&self) -> &T {
        &self.value
    }

    /// Returns a shared reference to the element in the set that compares
    /// equal to the probe key.
    ///
    /// This operation is `$O(\log n)$` on average.
    ///
    /// # Examples
    ///
               
                                                 
       
                                            
                      
                                                  
                                    
         
           
    #[inline]
    #[must_use]
    pub fn get(&self) -> &T
    where
        C: ComparatorKey<T, T>,
    {
        self.set
            .inner
            .get_fast(&self.value)
            .expect("OccupiedEntry invariant: element is present in set")
    }

    /// Consumes the entry and returns a shared reference to the element valid
    /// for the lifetime `'a` of the original set borrow.
    ///
    /// This operation is `$O(\log n)$` on average.
    ///
    /// # Examples
    ///
               
                                                 
       
                                            
                      
                                          
                                               
                                               
          
                          
           
    #[inline]
    #[must_use]
    pub fn into_ref(self) -> &'a T
    where
        C: ComparatorKey<T, T>,
    {
        let Self { set, value } = self;
        set.inner
            .get_fast(&value)
            .expect("OccupiedEntry invariant: element is present in set")
    }

    /// Removes the element from the set and returns it.
    ///
    /// This operation is `$O(\log n)$` on average.
    ///
    /// # Examples
    ///
               
                                                 
       
                                            
                      
                                    
                                             
                                               
          
                         
                                   
           
    #[inline]
    pub fn remove(self) -> T
    where
        C: ComparatorKey<T, T>,
    {
        self.set
            .inner
            .take_first(&self.value)
            .expect("OccupiedEntry invariant: element is present in set")
    }
}

// MARK: SkipSet::entry

impl<T, C: Comparator<T>, G: LevelGenerator, const N: usize> SkipSet<T, N, C, G> {
    /// Returns an [`Entry`] for the given `value`.
    ///
    /// The entry is [`Entry::Occupied`] if an element comparing equal to
    /// `value` is already in the set, or [`Entry::Vacant`] otherwise.
    ///
    /// This operation is `$O(\log n)$` on average.
    ///
    /// # Examples
    ///
               
                                                 
       
                                            
                                 
                                  
           
    #[inline]
    pub fn entry(&mut self, value: T) -> Entry<'_, T, N, C, G>
    where
        C: ComparatorKey<T, T>,
    {
        if self.inner.contains(&value) {
            Entry::Occupied(OccupiedEntry { set: self, value })
        } else {
            Entry::Vacant(VacantEntry { set: self, value })
        }
    }
}

// MARK: Debug

impl<T: fmt::Debug, C: Comparator<T> + ComparatorKey<T, T>, G: LevelGenerator, const N: usize>
    fmt::Debug for Entry<'_, T, N, C, G>
{
    #[inline]
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::Occupied(e) => fmt::Debug::fmt(e, f),
            Self::Vacant(e) => fmt::Debug::fmt(e, f),
        }
    }
}

impl<T: fmt::Debug, C: Comparator<T>, G: LevelGenerator, const N: usize> fmt::Debug
    for VacantEntry<'_, T, N, C, G>
{
    #[inline]
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.debug_struct("VacantEntry")
            .field("key", &self.value)
            .finish()
    }
}

impl<T: fmt::Debug, C: Comparator<T> + ComparatorKey<T, T>, G: LevelGenerator, const N: usize>
    fmt::Debug for OccupiedEntry<'_, T, N, C, G>
{
    #[inline]
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.debug_struct("OccupiedEntry")
            .field("element", self.get())
            .finish()
    }
}

            
           
                                     

                     
                                                             

                                                 
                                     
                          
                          
         
           
     

                  

           
                                    
                                            
                                                          
     

           
                                   
                                        
                                                          
     

           
                                      
                                           
                                                            
     

           
                               
                                           
                                                            
     

           
                              
                                           
                                                            
     

           
                                         
                                          
                                                                                
                      
                      
                                                          
     

           
                                           
                                          
                                                                                
                      
                      
                                                            
     

                       

           
                           
                                            
                                           
     

           
                             
                                     
                                           
     

                             

           
                                   
                                            
                                                 
                                 
                                  
     

           
                                             
                                     
                                                 
                                 
     

           
                                      
                                          
                                                                                
                      
                                                 
                                                 
                                 
     

                                  

           
                                        
                                            
                               
                                                
                          
             
           
                          
                        
                                 
     

           
                                                  
                                     
                   
                     
                                                                 
                          
                                 
     

                              

           
                                            
                                            
                                  
                                  
                                 
     

           
                                              
                                     
                                  
                                 
     

                             

           
                           
                                            
                                                 
                                     
                
                                      
         
     

                                    

           
                                            
                                            
                                                 
                                           
                
                                      
         
                                
     

                                

           
                              
                                            
                                                
                                       
                
                                      
         
                                  
                                 
     

           
                                       
                                         
                                                
                       
                
                                      
         
                                          
     

           
                                      
                                        
                                                 
                       
                
                                      
         
                                          
     

           
                                                
                                          
                                                                                
                      
                      
                                                
                                       
                
                                      
         
                                 
                                                           
     

                               

           
                             
                                     
                                                  
                                    
                
                                        
         
     

                               

           
                             
                                           
                                                  
                                    
                
                                        
         
     

           
                                   
                                           
                                                  
                                    
                
                                        
         
     

           
                                               
                                          
                                                                                
                      
                      
                      
                                                  
                                    
                
                                        
         
     

                                    

           
                                  
                                           
                                          
                                               
                                                            
          
                          
     

           
                                           
                                                                         
                                      
                                           
                                               
                                                            
          
                                                           
                           
     

                                  

           
                                
                                           
                                    
                                             
                                                            
          
                         
                                 
                                   
     

           
                                              
                                           
                                    
                                             
                                                            
          
                         
                                          
     

           
                                             
                                           
                                    
                                             
                                                            
          
                         
                                         
     

           
                                                  
                                          
                                                                                
                      
                      
                      
                                    
                                             
                                                            
          
                         
                                 
                                   
     

                  

           
                             
                                            
                                                
                                     
                                               
                                     
                
                                      
         
     

           
                               
                                     
                                                  
                                     
                                                 
                                     
                
                                        
         
     

           
                             
                                            
                                              
                                           
     

           
                               
                                     
                                              
                                             
     
 
