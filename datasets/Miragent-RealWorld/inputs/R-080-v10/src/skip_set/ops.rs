//! Operator overloads (`&`, `|`, `^`, `-`) for [`SkipSet`](super::SkipSet).
//!
//! Each operator mirrors the `std` [`BTreeSet`] convention: `&Set OP &Set -> Set`,
//! and delegates to the corresponding set-operation iterator from
//! [`set_ops`](super::set_ops).
//!
//! | Expression | Set operation        | Method                           |
//! |------------|----------------------|----------------------------------|
//! | `&a & &b`  | Intersection         | [`intersection`]                 |
//! | `&a \| &b` | Union                | [`union`]                        |
//! | `&a ^ &b`  | Symmetric difference | [`symmetric_difference`]         |
//! | `&a - &b`  | Difference           | [`difference`]                   |
//!
//! # Bounds
//!
//! All four operators require:
//!
//! - `T: Clone`: elements are cloned into the output set.
//! - `C: Clone`: the comparator is cloned from `self` so the result uses the
//!   same ordering.
//! - `G: Default`: a fresh level-generator is constructed for the output set.
//!
//! [`BTreeSet`]: std::collections::BTreeSet
//! [`intersection`]: super::SkipSet::intersection
//! [`union`]: super::SkipSet::union
//! [`symmetric_difference`]: super::SkipSet::symmetric_difference
//! [`difference`]: super::SkipSet::difference

use core::ops::{BitAnd, BitOr, BitXor, Sub};

use crate::{comparator::Comparator, level_generator::LevelGenerator, skip_set::SkipSet};

// MARK: BitAnd (&)

impl<T: Clone, C: Comparator<T> + Clone, G: LevelGenerator + Default, const N: usize>
    BitAnd<&SkipSet<T, N, C, G>> for &SkipSet<T, N, C, G>
{
    type Output = SkipSet<T, N, C, G>;

    /// Returns the intersection of `self` and `rhs` as a new [`SkipSet`].
    ///
    /// The output contains every element that appears in both sets. The output
    /// uses `self`'s comparator.
    ///
    /// # Examples
    ///
               
                                        
       
                                          
                                           
                                          
                                           
       
                        
                               
                                
                                
                                 
                                 
           
    #[inline]
    fn bitand(self, rhs: &SkipSet<T, N, C, G>) -> SkipSet<T, N, C, G> {
        let mut out = SkipSet::with_comparator_and_level_generator(
            self.inner.comparator().clone(),
            G::default(),
        );
        for item in self.intersection(rhs) {
            out.insert(item.clone());
        }
        out
    }
}

// MARK: BitOr (|)

impl<T: Clone, C: Comparator<T> + Clone, G: LevelGenerator + Default, const N: usize>
    BitOr<&SkipSet<T, N, C, G>> for &SkipSet<T, N, C, G>
{
    type Output = SkipSet<T, N, C, G>;

    /// Returns the union of `self` and `rhs` as a new [`SkipSet`].
    ///
    /// The output contains every element that appears in either set. When both
    /// sets contain equal elements, the element from `self` is kept. The output
    /// uses `self`'s comparator.
    ///
    /// # Examples
    ///
               
                                        
       
                                          
                                           
                                          
                                           
       
                        
                               
                                
                                
                                
                                
           
    #[inline]
    fn bitor(self, rhs: &SkipSet<T, N, C, G>) -> SkipSet<T, N, C, G> {
        let mut out = SkipSet::with_comparator_and_level_generator(
            self.inner.comparator().clone(),
            G::default(),
        );
        for item in self.union(rhs) {
            out.insert(item.clone());
        }
        out
    }
}

// MARK: BitXor (^)

impl<T: Clone, C: Comparator<T> + Clone, G: LevelGenerator + Default, const N: usize>
    BitXor<&SkipSet<T, N, C, G>> for &SkipSet<T, N, C, G>
{
    type Output = SkipSet<T, N, C, G>;

    /// Returns the symmetric difference of `self` and `rhs` as a new
    /// [`SkipSet`].
    ///
    /// The output contains every element that is in `self` or `rhs` but not in
    /// both. The output uses `self`'s comparator.
    ///
    /// # Examples
    ///
               
                                        
       
                                          
                                           
                                          
                                           
       
                        
                               
                                
                                
                                 
                                 
           
    #[inline]
    fn bitxor(self, rhs: &SkipSet<T, N, C, G>) -> SkipSet<T, N, C, G> {
        let mut out = SkipSet::with_comparator_and_level_generator(
            self.inner.comparator().clone(),
            G::default(),
        );
        for item in self.symmetric_difference(rhs) {
            out.insert(item.clone());
        }
        out
    }
}

// MARK: Sub (-)

impl<T: Clone, C: Comparator<T> + Clone, G: LevelGenerator + Default, const N: usize>
    Sub<&SkipSet<T, N, C, G>> for &SkipSet<T, N, C, G>
{
    type Output = SkipSet<T, N, C, G>;

    /// Returns the difference of `self` and `rhs` as a new [`SkipSet`].
    ///
    /// The output contains every element that is in `self` but not in `rhs`.
    /// The output uses `self`'s comparator.
    ///
    /// # Examples
    ///
               
                                        
       
                                          
                                           
                                          
                                           
       
                        
                               
                                
                                 
                                 
           
    #[inline]
    fn sub(self, rhs: &SkipSet<T, N, C, G>) -> SkipSet<T, N, C, G> {
        let mut out = SkipSet::with_comparator_and_level_generator(
            self.inner.comparator().clone(),
            G::default(),
        );
        for item in self.difference(rhs) {
            out.insert(item.clone());
        }
        out
    }
}

            
           
                            

                                     

                       
                                        

                      

                                                 
                                   
                          
                        
         
         
     

             
                                           
                                                     
      
                                              
                
     

                                                                             

                                               
                                                        
                                                                  
                          
                        
         
         
     

                                                              
                                                 
                                                            
     

                                               
                                                            
     

                       

           
                             
                              
                              
                        
                              
     

           
                                     
                                     
                              
                        
                              
     

           
                                     
                              
                                     
                        
                              
     

           
                          
                                     
                                     
                        
                              
     

           
                             
                                        
                                        
                        
                                         
     

           
                        
                                  
                                        
                        
                                         
     

           
                            
                                     
                        
                                            
     

           
                             
                                     
                                     
                                      
                                       
                            
     

           
                                   
                                                                         
                                         
                                         
                        
                                             
     

                      

           
                            
                              
                              
                        
                              
     

           
                                   
                                     
                              
                        
                                            
     

           
                                   
                              
                                     
                        
                                            
     

           
                         
                                     
                                     
                        
                                                     
     

           
                            
                                     
                                     
                        
                                               
     

           
                           
                                     
                        
                                            
     

           
                            
                                     
                                     
                                      
                                       
                            
     

           
                                  
                                         
                                         
                        
                                                   
     

                       

           
                             
                              
                              
                        
                              
     

           
                                     
                                     
                              
                        
                                            
     

           
                          
                                     
                        
                              
     

           
                          
                                     
                                     
                        
                                                     
     

           
                             
                                        
                                        
                        
                                               
     

           
                             
                                     
                                     
                                      
                                       
                            
     

           
                                   
                                         
                                         
                        
                                             
     

                    

           
                          
                              
                              
                        
                              
     

           
                                    
                                     
                              
                        
                                            
     

           
                                    
                              
                                     
                        
                              
     

           
                       
                                     
                                     
                        
                                            
     

           
                          
                                        
                                        
                        
                                         
     

           
                   
                                     
                        
                              
     

           
                       
                                     
                                           
                        
                              
     

           
                                
                                            
                                      
                        
                                             
     
 
