//! Standard trait implementations for [`SkipSet`](super::SkipSet):
//! `Debug`, `Clone`, `PartialEq`, `Eq`, `PartialOrd`, `Ord`, `Hash`,
//! `Extend`, `FromIterator`.

use core::{
    cmp::Ordering,
    fmt,
    hash::{Hash, Hasher},
};

use crate::{comparator::Comparator, level_generator::LevelGenerator, skip_set::SkipSet};

// MARK: Debug

impl<T: fmt::Debug, C: Comparator<T>, G: LevelGenerator, const N: usize> fmt::Debug
    for SkipSet<T, N, C, G>
{
    /// Formats the set using the debug set notation, e.g. `{1, 2, 3}`.
    ///
    /// Elements are printed in sorted order.
    ///
    /// # Examples
    ///
               
                                        
       
                                                 
                                                    
           
    #[inline]
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.debug_set().entries(self.iter()).finish()
    }
}

// MARK: Clone

impl<T: Clone, C: Comparator<T> + Clone, G: LevelGenerator + Clone, const N: usize> Clone
    for SkipSet<T, N, C, G>
{
    /// Returns a deep clone of the set.
    ///
    /// The cloned set has the same elements in the same sorted order.
    /// The comparator and level generator are both cloned.
    ///
    /// This operation is `$O(n)$`.
    ///
    /// # Examples
    ///
               
                                        
       
                                                 
                                 
                                
           
    #[inline]
    fn clone(&self) -> Self {
        Self {
            inner: self.inner.clone(),
        }
    }
}

// MARK: PartialEq / Eq

impl<
    T: PartialEq,
    C1: Comparator<T>,
    C2: Comparator<T>,
    G1: LevelGenerator,
    G2: LevelGenerator,
    const N: usize,
> PartialEq<SkipSet<T, N, C2, G2>> for SkipSet<T, N, C1, G1>
{
    /// Returns `true` if `self` and `other` contain the same elements in the
    /// same sorted order.
    ///
    /// The comparators and level generators do not need to match.
    ///
    /// # Examples
    ///
               
                                        
       
                                               
                                               
                         
       
                                               
                         
           
    #[inline]
    fn eq(&self, other: &SkipSet<T, N, C2, G2>) -> bool {
        self.len() == other.len() && self.iter().zip(other.iter()).all(|(a, b)| a == b)
    }
}

impl<T: Eq, C: Comparator<T>, G: LevelGenerator, const N: usize> Eq for SkipSet<T, N, C, G> {}

// MARK: PartialOrd / Ord

impl<T: PartialOrd, C: Comparator<T>, G: LevelGenerator, const N: usize> PartialOrd
    for SkipSet<T, N, C, G>
{
    /// Compares two sets lexicographically by element value.
    ///
    /// Returns `None` if any pair of corresponding elements returns `None`
    /// from their own `partial_cmp`.
    ///
    /// # Examples
    ///
               
                                        
                                
       
                                            
                                            
                                                            
           
    #[inline]
    fn partial_cmp(&self, other: &Self) -> Option<Ordering> {
        self.iter().partial_cmp(other.iter())
    }
}

impl<T: Ord, C: Comparator<T>, G: LevelGenerator, const N: usize> Ord for SkipSet<T, N, C, G> {
    /// Compares two sets lexicographically by element value.
    ///
    /// # Examples
    ///
               
                                        
                                
       
                                            
                                            
                                              
           
    #[inline]
    fn cmp(&self, other: &Self) -> Ordering {
        self.iter().cmp(other.iter())
    }
}

// MARK: Hash

impl<T: Hash, C: Comparator<T>, G: LevelGenerator, const N: usize> Hash for SkipSet<T, N, C, G> {
    /// Hashes the length followed by each element in sorted order.
    ///
    /// Two sets that compare equal with `==` will produce the same hash.
    ///
    /// # Examples
    ///
               
                                        
                                                      
                                      
       
                                             
                                             
                             
                      
         
       
                                               
                                               
                                             
           
    #[inline]
    fn hash<H: Hasher>(&self, state: &mut H) {
        self.len().hash(state);
        for item in self {
            item.hash(state);
        }
    }
}

// MARK: Extend

impl<T, C: Comparator<T>, G: LevelGenerator, const N: usize> Extend<T> for SkipSet<T, N, C, G> {
    /// Inserts all items from `iter` into the set, skipping duplicates.
    ///
    /// # Examples
    ///
               
                                        
       
                                                  
                              
                                                                
                                            
           
    #[inline]
    fn extend<I: IntoIterator<Item = T>>(&mut self, iter: I) {
        for item in iter {
            self.insert(item);
        }
    }
}

impl<'a, T: Copy + 'a, C: Comparator<T>, G: LevelGenerator, const N: usize> Extend<&'a T>
    for SkipSet<T, N, C, G>
{
    /// Copies all items from `iter` and inserts them into the set, skipping
    /// duplicates.
    ///
    /// # Examples
    ///
               
                                        
       
                                                  
                                   
                                  
                                                                
                                            
           
    #[inline]
    fn extend<I: IntoIterator<Item = &'a T>>(&mut self, iter: I) {
        self.extend(iter.into_iter().copied());
    }
}

// MARK: FromIterator

impl<T, C: Comparator<T> + Default, G: LevelGenerator + Default, const N: usize> FromIterator<T>
    for SkipSet<T, N, C, G>
{
    /// Creates a set from an iterator.
    ///
    /// Elements are inserted in sorted order regardless of the iteration order
    /// of the source.  Duplicate elements are silently discarded.  The set uses
    /// the default comparator and level generator for the type parameters `C`
    /// and `G`.
    ///
    /// # Examples
    ///
               
                                        
       
                                                                   
                                                                
                                         
           
    #[inline]
    fn from_iter<I: IntoIterator<Item = T>>(iter: I) -> Self {
        let mut set = Self::with_comparator_and_level_generator(C::default(), G::default());
        set.extend(iter);
        set
    }
}

// MARK: From

impl<T, C: Comparator<T> + Default, G: LevelGenerator + Default, const N: usize, const M: usize>
    From<[T; M]> for SkipSet<T, N, C, G>
{
    /// Creates a set from a fixed-size array.
    ///
    /// Duplicate elements are silently discarded.  Uses the default comparator
    /// and level generator for `C` and `G`.
    ///
    /// # Examples
    ///
               
                                        
       
                                                    
                                                                
                                         
           
    #[inline]
    fn from(arr: [T; M]) -> Self {
        arr.into_iter().collect()
    }
}

impl<T, C: Comparator<T> + Default, G: LevelGenerator + Default, const N: usize> From<Vec<T>>
    for SkipSet<T, N, C, G>
{
    /// Creates a set from a `Vec`, consuming it.
    ///
    /// Duplicate elements are silently discarded.  Uses the default comparator
    /// and level generator for `C` and `G`.
    ///
    /// # Examples
    ///
               
                                        
       
                                                        
                                                                
                                         
           
    #[inline]
    fn from(vec: Vec<T>) -> Self {
        vec.into_iter().collect()
    }
}

            
           
              
                                             
                             
      

                                     

                       
                                        

                                                 
                                   
                          
                        
         
         
     

                                               
                                     
     

                                         
                                         
                         
                  
     

                  

           
                      
                                        
                                             
     

           
                          
                                       
                                   
                                                                       
     

           
             
                            
                                                                                
      
                       
                                       
                                                     
                                   
                                        
                                        
                                        
                                            
     

                  

           
                      
                                        
                                 
                                   
     

           
                          
                                       
                                 
                                               
     

           
                               
                                       
                                     
                         
                                 
                                    
     

           
                                
                                       
                                     
     

                           

           
                         
                              
                              
                         
     

           
                           
                                     
                                     
                         
     

           
                               
                                     
                                  
                        
     

           
                                
                                     
                                     
                        
     

           
                            
                              
                               
                        
     

           
                       
                                     
                         
     

                             

           
                                 
                                     
                                     
                                                                        
     

           
                           
                                  
                                  
                                                                       
     

           
                              
                                  
                                  
                                                                          
     

           
                                   
                                  
                                     
                                                                       
     

           
                                               
                              
                               
                                                                       
     

           
                        
                                     
                                     
                                                          
     

           
                       
                                  
                                  
                                                         
     

           
                               
                                                                        
                    
                   
                                                        
                                       
          
     

                 

           
                                    
                                     
                                     
                                             
     

           
                                
                                      
                                      
                                             
     

           
                                            
                                     
                                     
                                                                                                       
                                            
     

                      

           
                            
                                            
                              
                                            
     

           
                                  
                                        
                                 
                                               
     

           
                                 
                                           
                                               
                                            
     

                       

           
                                 
                                            
                               
                                  
                                            
     

           
                                       
                                        
                                      
                                  
                                               
     

                         

           
                          
                                                              
                                
     

           
                           
                                                                
                                            
     

           
                                 
                                                                      
                                            
     

           
                                      
                                
                 
                                               
                                                         
          
                                              
                    
         
                                                    
                                                                               
                                                                                 
                                                                
                                            
                                                            
                                                                          
     

                         

           
                            
                                                 
                                            
     

           
                                  
                                                       
                                            
     

           
                           
                                          
                                
     

                         

           
                          
                                                     
                                            
     

           
                                
                                                           
                                            
     

           
                         
                                              
                                
     
 
