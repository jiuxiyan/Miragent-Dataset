//! Set-algebra predicates and lazy iterator adapters for [`SkipSet`](super::SkipSet).
//!
//! This module provides:
//!
//! - Predicate methods: [`is_disjoint`], [`is_subset`], [`is_superset`]
//! - Lazy iterator adapters: [`Difference`], [`Intersection`],
//!   [`SymmetricDifference`], [`Union`]
//!
//! All iterator adapters run in `$O(n + m)$` time and require no extra allocation.
//!
//! [`is_disjoint`]: super::SkipSet::is_disjoint
//! [`is_subset`]: super::SkipSet::is_subset
//! [`is_superset`]: super::SkipSet::is_superset

use core::{cmp::Ordering, fmt, iter::FusedIterator};

use crate::{
    comparator::{Comparator, OrdComparator},
    level_generator::LevelGenerator,
    ordered_skip_list::Iter,
    skip_set::SkipSet,
};

/// Convenience alias for the peekable, sorted-element iterator used inside
/// all four set-operation adapters.
type PeekIter<'a, T, const N: usize> = core::iter::Peekable<Iter<'a, T, N>>;

// MARK: Difference

/// A lazy iterator over the elements of `self` that are not in `other`.
///
/// Constructed by [`SkipSet::difference`].
///
/// Elements are yielded in ascending order (as defined by the set's
/// comparator).  The iterator terminates when `self` is exhausted.
///
/// # Examples
///
           
                                    
   
                                      
                                          
                                      
                                    
   
                                                             
                             
       
#[must_use = "iterators are lazy and do nothing unless consumed"]
pub struct Difference<'a, T, const N: usize = 16, C: Comparator<T> = OrdComparator> {
    /// Peekable iterator over the elements of `self`.
    self_iter: PeekIter<'a, T, N>,
    /// Peekable iterator over the elements of `other`.
    other_iter: PeekIter<'a, T, N>,
    /// Comparator used to determine element order.
    comparator: &'a C,
}

impl<T: fmt::Debug, const N: usize, C: Comparator<T>> fmt::Debug for Difference<'_, T, N, C> {
    #[inline]
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.debug_list()
            .entries(Difference {
                self_iter: self.self_iter.clone(),
                other_iter: self.other_iter.clone(),
                comparator: self.comparator,
            })
            .finish()
    }
}

impl<'a, T, const N: usize, C: Comparator<T>> Iterator for Difference<'a, T, N, C> {
    type Item = &'a T;

    #[inline]
    fn next(&mut self) -> Option<Self::Item> {
        loop {
            // Peek without consuming; extract Ordering so both borrows end
            // before we call next() on either iterator.
            let ord = match (self.self_iter.peek(), self.other_iter.peek()) {
                (None, _) => return None,
                (Some(_), None) => Ordering::Less,
                (Some(a), Some(b)) => self.comparator.compare(*a, *b),
            };
            match ord {
                // Self element is strictly smaller → not in other → yield it.
                Ordering::Less => return self.self_iter.next(),
                // Equal → skip both (self element is in other).
                Ordering::Equal => {
                    self.self_iter.next();
                    self.other_iter.next();
                }
                // Other element is smaller → advance other, keep looking.
                Ordering::Greater => {
                    self.other_iter.next();
                }
            }
        }
    }

    #[inline]
    fn size_hint(&self) -> (usize, Option<usize>) {
        // Upper bound: at most as many elements as remain in self.
        (0, self.self_iter.size_hint().1)
    }
}

impl<T, const N: usize, C: Comparator<T>> FusedIterator for Difference<'_, T, N, C> {}

// MARK: Intersection

/// A lazy iterator over the elements present in both sets.
///
/// Constructed by [`SkipSet::intersection`].
///
/// Elements are yielded in ascending order (as defined by the set's
/// comparator).  The iterator terminates when either set is exhausted.
///
/// # Examples
///
           
                                    
   
                                      
                                       
                                      
                                       
   
                                                                
                              
       
#[must_use = "iterators are lazy and do nothing unless consumed"]
pub struct Intersection<'a, T, const N: usize = 16, C: Comparator<T> = OrdComparator> {
    /// Peekable iterator over the elements of `self`.
    self_iter: PeekIter<'a, T, N>,
    /// Peekable iterator over the elements of `other`.
    other_iter: PeekIter<'a, T, N>,
    /// Comparator used to determine element order.
    comparator: &'a C,
}

impl<T: fmt::Debug, const N: usize, C: Comparator<T>> fmt::Debug for Intersection<'_, T, N, C> {
    #[inline]
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.debug_list()
            .entries(Intersection {
                self_iter: self.self_iter.clone(),
                other_iter: self.other_iter.clone(),
                comparator: self.comparator,
            })
            .finish()
    }
}

impl<'a, T, const N: usize, C: Comparator<T>> Iterator for Intersection<'a, T, N, C> {
    type Item = &'a T;

    #[inline]
    fn next(&mut self) -> Option<Self::Item> {
        loop {
            let ord = match (self.self_iter.peek(), self.other_iter.peek()) {
                // Either exhausted → no more common elements.
                (None, _) | (_, None) => return None,
                (Some(a), Some(b)) => self.comparator.compare(*a, *b),
            };
            match ord {
                // Equal → present in both → yield from self.
                Ordering::Equal => {
                    self.other_iter.next();
                    return self.self_iter.next();
                }
                // Self is smaller → not in other → advance self.
                Ordering::Less => {
                    self.self_iter.next();
                }
                // Other is smaller → not in self → advance other.
                Ordering::Greater => {
                    self.other_iter.next();
                }
            }
        }
    }

    #[inline]
    fn size_hint(&self) -> (usize, Option<usize>) {
        // Upper bound: at most min(remaining_self, remaining_other).
        let a = self.self_iter.size_hint().1;
        let b = self.other_iter.size_hint().1;
        let upper = match (a, b) {
            (Some(x), Some(y)) => Some(x.min(y)),
            (Some(x), None) | (None, Some(x)) => Some(x),
            (None, None) => None,
        };
        (0, upper)
    }
}

impl<T, const N: usize, C: Comparator<T>> FusedIterator for Intersection<'_, T, N, C> {}

// MARK: SymmetricDifference

/// A lazy iterator over the elements in exactly one of the two sets.
///
/// Constructed by [`SkipSet::symmetric_difference`].
///
/// Elements are yielded in ascending order (as defined by the set's
/// comparator).
///
/// # Examples
///
           
                                    
   
                                      
                                       
                                      
                                       
   
                                                                      
                            
       
#[must_use = "iterators are lazy and do nothing unless consumed"]
pub struct SymmetricDifference<'a, T, const N: usize = 16, C: Comparator<T> = OrdComparator> {
    /// Peekable iterator over the elements of `self`.
    self_iter: PeekIter<'a, T, N>,
    /// Peekable iterator over the elements of `other`.
    other_iter: PeekIter<'a, T, N>,
    /// Comparator used to determine element order.
    comparator: &'a C,
}

impl<T: fmt::Debug, const N: usize, C: Comparator<T>> fmt::Debug
    for SymmetricDifference<'_, T, N, C>
{
    #[inline]
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.debug_list()
            .entries(SymmetricDifference {
                self_iter: self.self_iter.clone(),
                other_iter: self.other_iter.clone(),
                comparator: self.comparator,
            })
            .finish()
    }
}

impl<'a, T, const N: usize, C: Comparator<T>> Iterator for SymmetricDifference<'a, T, N, C> {
    type Item = &'a T;

    #[inline]
    fn next(&mut self) -> Option<Self::Item> {
        loop {
            let ord = match (self.self_iter.peek(), self.other_iter.peek()) {
                // Self exhausted → drain other.
                (None, _) => return self.other_iter.next(),
                // Other exhausted → drain self.
                (Some(_), None) => return self.self_iter.next(),
                (Some(a), Some(b)) => self.comparator.compare(*a, *b),
            };
            match ord {
                // Self element is smaller → only in self → yield it.
                Ordering::Less => return self.self_iter.next(),
                // Other element is smaller → only in other → yield it.
                Ordering::Greater => return self.other_iter.next(),
                // Equal → in both → skip both and continue.
                Ordering::Equal => {
                    self.self_iter.next();
                    self.other_iter.next();
                }
            }
        }
    }

    #[inline]
    fn size_hint(&self) -> (usize, Option<usize>) {
        // Upper bound: at most remaining_self + remaining_other elements.
        let a = self.self_iter.size_hint().1;
        let b = self.other_iter.size_hint().1;
        let upper = match (a, b) {
            (Some(x), Some(y)) => Some(x.saturating_add(y)),
            _ => None,
        };
        (0, upper)
    }
}

impl<T, const N: usize, C: Comparator<T>> FusedIterator for SymmetricDifference<'_, T, N, C> {}

// MARK: Union

/// A lazy iterator over the elements in either or both sets.
///
/// Constructed by [`SkipSet::union`].
///
/// Elements are yielded in ascending order (as defined by the set's
/// comparator).  When an element appears in both sets, it is yielded once.
///
/// # Examples
///
           
                                    
   
                                      
                                       
                                      
                                       
   
                                                     
                                
       
#[must_use = "iterators are lazy and do nothing unless consumed"]
pub struct Union<'a, T, const N: usize = 16, C: Comparator<T> = OrdComparator> {
    /// Peekable iterator over the elements of `self`.
    self_iter: PeekIter<'a, T, N>,
    /// Peekable iterator over the elements of `other`.
    other_iter: PeekIter<'a, T, N>,
    /// Comparator used to determine element order.
    comparator: &'a C,
}

impl<T: fmt::Debug, const N: usize, C: Comparator<T>> fmt::Debug for Union<'_, T, N, C> {
    #[inline]
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.debug_list()
            .entries(Union {
                self_iter: self.self_iter.clone(),
                other_iter: self.other_iter.clone(),
                comparator: self.comparator,
            })
            .finish()
    }
}

impl<'a, T, const N: usize, C: Comparator<T>> Iterator for Union<'a, T, N, C> {
    type Item = &'a T;

    #[inline]
    fn next(&mut self) -> Option<Self::Item> {
        let ord = match (self.self_iter.peek(), self.other_iter.peek()) {
            // Self exhausted → drain other.
            (None, _) => return self.other_iter.next(),
            // Other exhausted → drain self.
            (Some(_), None) => return self.self_iter.next(),
            (Some(a), Some(b)) => self.comparator.compare(*a, *b),
        };
        match ord {
            // Self element is smaller → yield it.
            Ordering::Less => self.self_iter.next(),
            // Other element is smaller → yield it.
            Ordering::Greater => self.other_iter.next(),
            // Equal → advance both, yield from self (one occurrence only).
            Ordering::Equal => {
                self.other_iter.next();
                self.self_iter.next()
            }
        }
    }

    #[inline]
    fn size_hint(&self) -> (usize, Option<usize>) {
        // Upper bound: at most remaining_self + remaining_other elements.
        let a = self.self_iter.size_hint().1;
        let b = self.other_iter.size_hint().1;
        let upper = match (a, b) {
            (Some(x), Some(y)) => Some(x.saturating_add(y)),
            _ => None,
        };
        (0, upper)
    }
}

impl<T, const N: usize, C: Comparator<T>> FusedIterator for Union<'_, T, N, C> {}

// MARK: SkipSet methods

impl<T, C: Comparator<T>, G: LevelGenerator, const N: usize> SkipSet<T, N, C, G> {
    /// Returns `true` if the set has no elements in common with `other`.
    ///
    /// Equivalent to checking that the intersection is empty. Runs in `$O(n + m)$`
    /// time and terminates early on the first common element.
    ///
    /// # Examples
    ///
               
                                        
       
                                          
                                           
                                          
                                           
       
                                   
                    
                                    
           
    #[inline]
    #[must_use]
    pub fn is_disjoint(&self, other: &Self) -> bool {
        let mut ai = self.inner.iter().peekable();
        let mut bi = other.inner.iter().peekable();
        loop {
            let ord = match (ai.peek(), bi.peek()) {
                (None, _) | (_, None) => return true,
                (Some(a), Some(b)) => self.inner.comparator().compare(*a, *b),
            };
            match ord {
                Ordering::Equal => return false,
                Ordering::Less => {
                    ai.next();
                }
                Ordering::Greater => {
                    bi.next();
                }
            }
        }
    }

    /// Returns `true` if every element of `self` is also in `other`.
    ///
    /// Runs in `$O(n + m)$` time and terminates early when an element of `self`
    /// is found that is not present in `other`.
    ///
    /// # Examples
    ///
               
                                        
       
                                          
                                        
                                          
                                           
       
                                 
                                  
           
    #[inline]
    #[must_use]
    pub fn is_subset(&self, other: &Self) -> bool {
        if self.len() > other.len() {
            return false;
        }
        let mut ai = self.inner.iter().peekable();
        let mut bi = other.inner.iter().peekable();
        loop {
            let ord = match (ai.peek(), bi.peek()) {
                // All elements of self were found in other.
                (None, _) => return true,
                // Elements remain in self but other is exhausted.
                (Some(_), None) => return false,
                (Some(a), Some(b)) => self.inner.comparator().compare(*a, *b),
            };
            match ord {
                // Found in other; advance both.
                Ordering::Equal => {
                    ai.next();
                    bi.next();
                }
                // Self element not found in other.
                Ordering::Less => return false,
                // Other element smaller; advance other.
                Ordering::Greater => {
                    bi.next();
                }
            }
        }
    }

    /// Returns `true` if every element of `other` is also in `self`.
    ///
    /// Equivalent to `other.is_subset(self)`.
    ///
    /// # Examples
    ///
               
                                        
       
                                          
                                           
                                          
                                        
       
                                   
                                    
           
    #[inline]
    #[must_use]
    pub fn is_superset(&self, other: &Self) -> bool {
        other.is_subset(self)
    }

    /// Returns a lazy iterator over the elements in `self` that are not in
    /// `other`, in ascending order.
    ///
    /// # Examples
    ///
               
                                        
       
                                          
                                              
                                          
                                        
       
                                                                 
                                 
           
    #[inline]
    pub fn difference<'a>(&'a self, other: &'a Self) -> Difference<'a, T, N, C> {
        Difference {
            self_iter: self.inner.iter().peekable(),
            other_iter: other.inner.iter().peekable(),
            comparator: self.inner.comparator(),
        }
    }

    /// Returns a lazy iterator over the elements present in both sets, in
    /// ascending order.
    ///
    /// # Examples
    ///
               
                                        
       
                                          
                                           
                                          
                                           
       
                                                                    
                                  
           
    #[inline]
    pub fn intersection<'a>(&'a self, other: &'a Self) -> Intersection<'a, T, N, C> {
        Intersection {
            self_iter: self.inner.iter().peekable(),
            other_iter: other.inner.iter().peekable(),
            comparator: self.inner.comparator(),
        }
    }

    /// Returns a lazy iterator over the elements in exactly one of the two
    /// sets, in ascending order.
    ///
    /// # Examples
    ///
               
                                        
       
                                          
                                           
                                          
                                           
       
                                                                          
                                
           
    #[inline]
    pub fn symmetric_difference<'a>(&'a self, other: &'a Self) -> SymmetricDifference<'a, T, N, C> {
        SymmetricDifference {
            self_iter: self.inner.iter().peekable(),
            other_iter: other.inner.iter().peekable(),
            comparator: self.inner.comparator(),
        }
    }

    /// Returns a lazy iterator over the elements in either or both sets, in
    /// ascending order.  Duplicate elements (present in both) are yielded
    /// only once.
    ///
    /// # Examples
    ///
               
                                        
       
                                          
                                           
                                          
                                           
       
                                                         
                                    
           
    #[inline]
    pub fn union<'a>(&'a self, other: &'a Self) -> Union<'a, T, N, C> {
        Union {
            self_iter: self.inner.iter().peekable(),
            other_iter: other.inner.iter().peekable(),
            comparator: self.inner.comparator(),
        }
    }
}

            
           
                            

                                     

                       
                                        

                                                                          
                                                                          
             
                                           
                                                  
      
                                              
                
     

                                                                             

                                               
                                                                                             
                                                        
                                                                    
                          
                          
         
           
     

                                                 
                                     
                          
                          
         
           
     

                                                                     
                                          
     

                                                                      
                                            
     

                                                                    
                                                    
     

                                                                      
                                     
     

                        

           
                                 
                              
                              
                                   
     

           
                                 
                              
                                     
                                   
     

           
                                  
                                     
                              
                                   
     

           
                                 
                                     
                                     
                                   
     

           
                                      
                                     
                                     
                                    
     

           
                                     
                                     
                                     
                                    
     

           
                                            
                                     
                                     
                                    
     

           
                                        
                                  
                                      
                                          
                                   
                    
                                    
     

                      

           
                               
                              
                              
                                 
     

           
                                                
                              
                                  
                                 
     

           
                                                    
                               
                              
                                  
     

           
                                  
                                  
                                     
                                 
     

           
                               
                                     
                                     
                                 
     

           
                                                      
                                     
                                     
                                  
     

           
                                      
                                     
                                  
                                  
     

           
                                        
                                  
                                  
                                  
     

                        

           
                            
                                     
                                  
                                   
                                    
     

           
                                 
                                     
                                     
                                   
                                   
     

           
                                                 
                              
                              
                                   
     

                       

           
                                
                              
                              
                                                            
     

           
                                
                              
                                     
                                                            
     

           
                                 
                                     
                              
                                                        
     

           
                              
                                     
                                     
                                                        
     

           
                               
                                     
                                     
                                                            
     

           
                                     
                                        
                                  
                                                     
     

           
                                  
                                  
                                        
                                                            
     

           
                                     
                                           
                                  
                                                        
     

           
                                       
                                   
                                         
                                   
                                                               
                                                                   
                                                                 
                                     
     

           
                               
                                        
                                  
                                    
                                        
                          
                                                                             
     

                         

           
                                  
                              
                              
                                                             
     

           
                                  
                              
                                     
                                                             
     

           
                                   
                                     
                              
                                                             
     

           
                                
                                     
                                     
                                                             
     

           
                                 
                                     
                                     
                                                         
     

           
                                       
                                     
                                     
                                                      
     

           
                                     
                                  
                                        
                                                      
     

           
                                         
                                                     
                                         
                                      
                                                                    
                                                               
     

                                 

           
                                          
                              
                              
                                                           
     

           
                                          
                              
                                     
                                                       
     

           
                                           
                                     
                              
                                                       
     

           
                                        
                                     
                                     
                                                                
     

           
                                         
                                     
                                     
                                                           
     

           
                                               
                                     
                                     
                                                    
     

           
                                                 
                         
                                         
                                         
                                                                       
                                                                          
                                    
     

                  

           
                           
                              
                              
                                                             
     

           
                           
                              
                                     
                                                         
     

           
                            
                                     
                              
                                                         
     

           
                         
                                     
                                     
                                                                  
     

           
                          
                                     
                                     
                                                         
     

           
                                
                                     
                                     
                                                            
     

           
                              
                                  
                                        
                                                            
     

           
                                  
                         
                                         
                                         
                                                                           
                                                         
                                        
     

           
                          
                                     
                                     
                               
                                        
                          
                                                                             
     

                  

           
                           
                                     
                               
                                 
                                 
                                
     

           
                             
                                     
                                     
                                   
                                 
                                
     

           
                                     
                                     
                                     
                                            
                                  
                                
     

           
                      
                                     
                                     
                            
                                 
                                         
     
 
