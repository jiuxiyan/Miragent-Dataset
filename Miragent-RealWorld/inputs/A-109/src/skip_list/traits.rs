//! Standard trait implementations for [`SkipList`](super::SkipList):
//! `Debug`, `Clone`, `PartialEq`, `Eq`, `PartialOrd`, `Ord`, `Hash`,
//! `Extend`, `FromIterator`, and `From`.

use core::{
    cmp::Ordering,
    fmt,
    hash::{Hash, Hasher},
};

use crate::{level_generator::LevelGenerator, skip_list::SkipList};

// MARK: Debug

impl<T: fmt::Debug, G: LevelGenerator, const N: usize> fmt::Debug for SkipList<T, N, G> {
    /// Formats the list as a debug list, e.g. `[1, 2, 3]`.
    ///
    /// # Examples
    ///
           
                               
       
                                                   
                                                     
           
    #[inline]
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.debug_list().entries(self.iter()).finish()
    }
}

// MARK: Clone

impl<T: Clone, G: LevelGenerator + Clone, const N: usize> Clone for SkipList<T, N, G> {
    /// Returns a deep clone of the list.
    ///
    /// The cloned list has the same elements in the same order. The level
    /// generator is also cloned, so the clone shares the same probability
    /// distribution for future insertions but has its own independent state.
    ///
    /// This operation is `$O(n \log n)$`.
    ///
    /// # Examples
    ///
           
                               
       
                                                   
                                  
                                 
           
    #[inline]
    fn clone(&self) -> Self {
        let mut new_list = Self::with_level_generator(self.generator.clone());
        for item in self {
            new_list.push_back(item.clone());
        }
        new_list
    }
}

// MARK: PartialOrd / Ord

impl<T: PartialOrd, G: LevelGenerator, const N: usize> PartialOrd for SkipList<T, N, G> {
    /// Compares two lists lexicographically.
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

impl<T: Ord, G: LevelGenerator, const N: usize> Ord for SkipList<T, N, G> {
    /// Compares two lists lexicographically.
    ///
    /// # Examples
    ///
           
                               
       
                                                
                                                
                                                        
           
    #[inline]
    fn cmp(&self, other: &Self) -> Ordering {
        self.iter().cmp(other.iter())
    }
}

// MARK: PartialEq / Eq

impl<T: PartialEq, G: LevelGenerator, G2: LevelGenerator, const N: usize>
    PartialEq<SkipList<T, N, G2>> for SkipList<T, N, G>
{
    /// Returns `true` if `self` and `other` have the same length and all
    /// corresponding elements compare equal.
    ///
    /// The level generators (`G` and `G2`) do not need to match.
    ///
    /// # Examples
    ///
           
                               
       
                                                
                                                
                         
       
                                                
                         
           
    #[inline]
    fn eq(&self, other: &SkipList<T, N, G2>) -> bool {
        self.len() == other.len() && self.iter().zip(other.iter()).all(|(a, b)| a == b)
    }
}

impl<T: Eq, G: LevelGenerator, const N: usize> Eq for SkipList<T, N, G> {}

// MARK: Hash

impl<T: Hash, G: LevelGenerator, const N: usize> Hash for SkipList<T, N, G> {
    /// Hashes the length followed by each element in order.
    ///
    /// Two lists with the same elements in the same order produce the same
    /// hash value. This is consistent with the behavior of slices and
    /// `Vec`.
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

impl<T, G: LevelGenerator, const N: usize> Extend<T> for SkipList<T, N, G> {
    /// Appends all items from `iter` to the back of the list.
    ///
    /// # Examples
    ///
           
                               
       
                                                                                    
                               
                                                       
                                         
           
    #[inline]
    fn extend<I: IntoIterator<Item = T>>(&mut self, iter: I) {
        for item in iter {
            self.push_back(item);
        }
    }
}

impl<'a, T: Copy + 'a, G: LevelGenerator, const N: usize> Extend<&'a T> for SkipList<T, N, G> {
    /// Copies all items from `iter` and appends them to the back of the list.
    ///
    /// # Examples
    ///
           
                               
       
                                                                   
                               
                                   
                                                       
                                         
           
    #[inline]
    fn extend<I: IntoIterator<Item = &'a T>>(&mut self, iter: I) {
        self.extend(iter.into_iter().copied());
    }
}

// MARK: FromIterator / From

impl<T, G: LevelGenerator + Default, const N: usize> FromIterator<T> for SkipList<T, N, G> {
    /// Creates a list from an iterator by appending each item to the back.
    ///
    /// # Examples
    ///
           
                               
       
                                                                  
                                                                        
           
    #[inline]
    fn from_iter<I: IntoIterator<Item = T>>(iter: I) -> Self {
        let mut list = Self::with_level_generator(G::default());
        list.extend(iter);
        list
    }
}

impl<T, G: LevelGenerator + Default, const N: usize, const M: usize> From<[T; M]>
    for SkipList<T, N, G>
{
    /// Creates a list from a fixed-size array.
    ///
    /// # Examples
    ///
           
                               
       
                                                       
                                  
           
    #[inline]
    fn from(arr: [T; M]) -> Self {
        arr.into_iter().collect()
    }
}

impl<T, G: LevelGenerator + Default, const N: usize> From<Vec<T>> for SkipList<T, N, G> {
    /// Creates a list from a `Vec`, consuming it.
    ///
    /// # Examples
    ///
           
                               
       
                                                        
                                  
           
    #[inline]
    fn from(vec: Vec<T>) -> Self {
        vec.into_iter().collect()
    }
}

            
           
                                                  

                               

                             

           
                          
                                           
                                           
                            
                           
                           
         
                                                          
     

           
                              
                                           
                                           
                         
                           
         
                            
                           
         
                       
     

           
                                   
                                           
                                           
                         
                           
         
                             
                           
         
                       
     

           
                                  
                                       
                                       
                                                                        
     

                                

           
                              
                                                                
                                 
     

           
                                 
                                                                        
                                                       
                                         
     

           
                     
                                                       
                                                       
                                      
     

           
                           
                                                                                   
                                                         
                                 
     

           
                   
                              
                                            
                                                       
                                   
     

           
                         
                                                            
                                 
     

                   

           
                                        
                                              
                          
                               
                                                       
                                      
     

           
                                  
                                              
                          
                                                                                   
                                    
                                  
     

           
                                      
                                              
                           
                                  
                                   
                                                       
                                          
     

                 

           
                                     
                  
                                                 
                                 
          

                                           
                                           
                            
                           
                           
         
                      
                                             
                           
                      
          
                      
                                             
                           
                      
          
                                   
     

           
                                       
                  
                                                 
                                 
          

                                           
                                           
                            
                           
         
                            
                           
         
                      
                                             
                           
                      
          
                      
                                             
                           
                      
          
                                   
     

                           

           
                         
                                       
                                       
                         
     

           
                           
                                           
                                           
                            
                           
                           
         
                         
     

           
                                
                                           
                                           
                            
                           
         
                            
                           
         
                         
     

           
                               
                                           
                                           
                            
                           
         
                         
                           
         
                         
     

                  

           
                      
                                          
                                  
                                   
     

           
                         
                                              
                                  
                              
         
                                  
                                                         
                                         
     

           
                               
                                              
                               
                              
         
                                      
                             
                                  
                                    
     

                  

           
                      
                                          
                                              
     

           
                       
                                              
                           
                                                
     

           
                         
                                              
                            
                              
         
                                                     
     

           
                                
                                               
                                     
                              
         
                                                                 
     
 
