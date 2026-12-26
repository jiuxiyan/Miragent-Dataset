//! Standard trait implementations for
//! [`OrderedSkipList`](super::OrderedSkipList):
//! `Debug`, `Clone`, `PartialEq`, `Eq`, `PartialOrd`, `Ord`, `Hash`,
//! `Extend`, `FromIterator`, and `From`.

use core::{
    cmp::Ordering,
    fmt,
    hash::{Hash, Hasher},
    ptr::NonNull,
};

use crate::{
    comparator::Comparator, level_generator::LevelGenerator, node::Node,
    ordered_skip_list::OrderedSkipList,
};

// MARK: Debug

impl<T: fmt::Debug, C: Comparator<T>, G: LevelGenerator, const N: usize> fmt::Debug
    for OrderedSkipList<T, N, C, G>
{
    /// Formats the list as a sequence of elements in sorted order.
    ///
    /// The output uses the standard debug-list format, for example `[1, 2, 3]`.
    ///
    /// # Examples
    ///
               
                                                         
       
                                                     
                       
                       
                       
                                                     
           
    #[inline]
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.debug_list().entries(self.iter()).finish()
    }
}

// MARK: Clone

impl<T: Clone, C: Comparator<T> + Clone, G: LevelGenerator + Clone, const N: usize> Clone
    for OrderedSkipList<T, N, C, G>
{
    /// Returns a deep clone of the list.
    ///
    /// The cloned list contains the same elements in the same sorted order.
    /// The comparator and level generator are both cloned, so the new list
    /// behaves identically to the original.
    ///
    /// # Examples
    ///
               
                                                         
       
                                                     
                       
                       
                       
       
                                  
                                 
       
                                         
                       
                                 
           
    #[expect(
        clippy::expect_used,
        reason = "`value()` returns None only for the head sentinel, which is never visited \
                  in the data-node walk; the expect fires only on invariant violations"
    )]
    #[expect(
        clippy::multiple_unsafe_ops_per_block,
        reason = "insert_after and rebuild touch provably disjoint heap nodes; \
                  splitting across blocks would require unsafe-crossing raw-pointer variables"
    )]
    #[inline]
    fn clone(&self) -> Self {
        let max_levels = self.head_ref().level();

        // SAFETY: Box::into_raw transfers ownership; freed in Drop.
        let new_head =
            unsafe { NonNull::new_unchecked(Box::into_raw(Box::new(Node::new(max_levels)))) };
        let mut new_list = Self {
            head: new_head,
            tail: None,
            len: self.len,
            comparator: self.comparator.clone(),
            generator: self.generator.clone(),
        };

        if self.is_empty() {
            return new_list;
        }

        // Walk self's sequential next chain, cloning each node at the same
        // tower height.  insert_after wires the prev/next chain; rebuild()
        // will wire all skip links in a single subsequent pass.
        //
        // SAFETY: self.head is a valid, live head sentinel.  Every src_nn is a
        // live data node owned by self.  new_head / prev_nn are exclusively
        // owned by new_list and have no other live references.
        let tail = unsafe {
            let mut prev_nn = new_head;
            let mut src_opt = self.head.as_ref().next();

            while let Some(src_nn) = src_opt {
                let src_node = src_nn.as_ref();
                let height = src_node.level();
                let val = src_node.value().expect("data node has a value").clone();
                // insert_after requires the inserted node to be detached; Node::with_value
                // creates a detached node (prev=None, next=None, all links=None).
                prev_nn = Node::insert_after(prev_nn, Node::with_value(height, val));
                src_opt = src_node.next();
            }

            Node::rebuild(new_head)
        };
        new_list.tail = tail;

        new_list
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
> PartialEq<OrderedSkipList<T, N, C2, G2>> for OrderedSkipList<T, N, C1, G1>
{
    /// Returns `true` if `self` and `other` have the same length and all
    /// corresponding elements compare equal.
    ///
    /// The comparators (`C1` and `C2`) and level generators (`G1` and `G2`)
    /// do not need to match.
    ///
    /// # Examples
    ///
               
                                                         
       
                                                  
                                                  
                            
                        
                        
         
                         
       
                    
                         
           
    #[inline]
    fn eq(&self, other: &OrderedSkipList<T, N, C2, G2>) -> bool {
        self.len() == other.len() && self.iter().zip(other.iter()).all(|(a, b)| a == b)
    }
}

impl<T: Eq, C: Comparator<T>, G: LevelGenerator, const N: usize> Eq
    for OrderedSkipList<T, N, C, G>
{
}

// MARK: PartialOrd / Ord

impl<T: PartialOrd, C: Comparator<T>, G: LevelGenerator, const N: usize> PartialOrd
    for OrderedSkipList<T, N, C, G>
{
    /// Compares two lists lexicographically by element value.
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

impl<T: Ord, C: Comparator<T>, G: LevelGenerator, const N: usize> Ord
    for OrderedSkipList<T, N, C, G>
{
    /// Compares two lists lexicographically by element value.
    ///
    /// # Examples
    ///
               
                                                         
       
                                                    
                                                       
                       
           
    #[inline]
    fn cmp(&self, other: &Self) -> Ordering {
        self.iter().cmp(other.iter())
    }
}

// MARK: Hash

impl<T: Hash, C: Comparator<T>, G: LevelGenerator, const N: usize> Hash
    for OrderedSkipList<T, N, C, G>
{
    /// Hashes the length followed by each element in sorted order.
    ///
    /// This matches the convention used by slices: two lists with the same
    /// elements produce the same hash value.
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

impl<T, C: Comparator<T>, G: LevelGenerator, const N: usize> Extend<T>
    for OrderedSkipList<T, N, C, G>
{
    /// Inserts all items from `iter` into their sorted positions.
    ///
    /// # Examples
    ///
               
                                                         
       
                                                     
                       
                               
                                                                           
           
    #[inline]
    fn extend<I: IntoIterator<Item = T>>(&mut self, iter: I) {
        match IntoIterator::into_iter(iter) {
            mut pending_items => while let Some(item) = Iterator::next(&mut pending_items) {
                self.insert(item);
            },
        }
    }
}

impl<'a, T: Copy + 'a, C: Comparator<T>, G: LevelGenerator, const N: usize> Extend<&'a T>
    for OrderedSkipList<T, N, C, G>
{
    /// Copies all items from `iter` and inserts them into their sorted
    /// positions.
    ///
    /// # Examples
    ///
               
                                                         
       
                                                     
                        
                                  
                                   
                                                                               
           
    #[inline]
    fn extend<I: IntoIterator<Item = &'a T>>(&mut self, iter: I) {
        self.extend(iter.into_iter().copied());
    }
}

// MARK: FromIterator / From

impl<T, C: Comparator<T> + Default, G: LevelGenerator + Default, const N: usize> FromIterator<T>
    for OrderedSkipList<T, N, C, G>
{
    /// Creates a sorted list from an iterator.
    ///
    /// Elements are inserted in sorted order regardless of the iteration order
    /// of the source.  The list uses the default comparator and level generator
    /// for the type parameters `C` and `G`.
    ///
    /// # Examples
    ///
               
                                                         
       
                                          
                                                                         
                                                                        
           
    #[inline]
    fn from_iter<I: IntoIterator<Item = T>>(iter: I) -> Self {
        let mut list = Self::with_comparator_and_level_generator(C::default(), G::default());
        list.extend(iter);
        list
    }
}

impl<T, C: Comparator<T> + Default, G: LevelGenerator + Default, const N: usize, const M: usize>
    From<[T; M]> for OrderedSkipList<T, N, C, G>
{
    /// Creates a sorted list from a fixed-size array.
    ///
    /// Uses the default comparator and level generator for `C` and `G`.
    ///
    /// # Examples
    ///
               
                                                         
       
                                                              
                                                                           
           
    #[inline]
    fn from(arr: [T; M]) -> Self {
        arr.into_iter().collect()
    }
}

impl<T, C: Comparator<T> + Default, G: LevelGenerator + Default, const N: usize> From<Vec<T>>
    for OrderedSkipList<T, N, C, G>
{
    /// Creates a sorted list from a `Vec`, consuming it.
    ///
    /// Uses the default comparator and level generator for `C` and `G`.
    ///
    /// # Examples
    ///
               
                                                         
       
                                                               
                                                                        
           
    #[inline]
    fn from(vec: Vec<T>) -> Self {
        vec.into_iter().collect()
    }
}

            
           
                                                  

                                      
                                        

                  

           
                      
                                                 
                                              
     

           
                       
                                                     
                        
                                                
     

           
                         
                                                     
                            
                           
         
                                  
                                                     
     

           
                                
                                                      
                                     
                           
         
                                                                 
     

                  

           
                      
                                                 
                                  
                                   
     

           
                         
                                                     
                                  
                           
         
                                  
                                                         
                                         
     

           
                               
                                                     
                               
                           
         
                                      
                          
                                  
                                    
     

           
                                  
                                                                       
                                                   
                                                              
                            
                           
         
                                  
                                                         
                                       
                                   
     

                           

           
                         
                                              
                                              
                         
     

           
                           
                                                  
                                                  
                            
                        
                        
         
                         
     

           
                                
                                                  
                                                  
                            
                        
         
                            
                        
         
                         
     

           
                               
                                                  
                                                  
                            
                        
         
                         
                        
         
                         
     

                             

           
                          
                                                  
                                                  
                            
                        
                        
         
                                                          
     

           
                              
                                                  
                                                  
                         
                        
         
                            
                        
         
                       
     

           
                                   
                                                  
                                                  
                         
                        
         
                             
                        
         
                       
     

           
                                  
                                              
                                              
                                                                        
     

                 

           
                                     
                  
                                                 
                                 
          

                                                  
                                                  
                            
                        
                        
         
                      
                                             
                           
                      
          
                      
                                             
                           
                      
          
                                   
     

           
                                         
                  
                                                 
                                 
          

                                                  
                                                  
                            
                        
         
                            
                        
         
                      
                                             
                           
                      
          
                      
                                             
                           
                      
          
                                   
     

                   

           
                                      
                                                     
                       
                               
                                                       
                                      
     

           
                                  
                                                     
                       
                                                                                    
                                    
                                  
     

           
                                      
                                                     
                        
                                  
                                   
                                                       
                                          
     

                                

           
                              
                                                                       
                                 
     

           
                                        
                                                                               
                                                       
                                         
     

           
                     
                                                              
                                                       
                                      
     

           
                           
                                                                                    
                                                                
                                 
     

           
                   
                              
                                                   
                                                       
                                   
     

           
                         
                                                                   
                                 
     

           
                                                      
                                                                               
                                                                            
                                                                         
                                                                        
     

           
                                         
                                                                           
                                     
                                                          
                                                                        
     

           
                                       
                                 
                                                              
                                                                        
     
 
