//! Standard trait implementations for [`SkipMap`](super::SkipMap):
//! `Debug`, `Clone`, `PartialEq`, `Eq`, `Hash`, `Extend`, `FromIterator`.

use core::{
    cmp::Ordering,
    fmt,
    hash::{Hash, Hasher},
    ptr::NonNull,
};

use super::SkipMap;
use crate::{comparator::Comparator, level_generator::LevelGenerator, node::Node};

// MARK: Debug

impl<K: fmt::Debug, V: fmt::Debug, C: Comparator<K>, G: LevelGenerator, const N: usize> fmt::Debug
    for SkipMap<K, V, N, C, G>
{
    /// Formats the map as `{k1: v1, k2: v2, ...}` in ascending key order.
    ///
    /// # Examples
    ///
               
                                        
       
                                                  
                           
                           
                                                              
           
    #[inline]
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.debug_map().entries(self.iter()).finish()
    }
}

// MARK: Clone

impl<K: Clone, V: Clone, C: Comparator<K> + Clone, G: LevelGenerator + Clone, const N: usize> Clone
    for SkipMap<K, V, N, C, G>
{
    /// Returns a deep clone of the map.
    ///
    /// The cloned map contains the same key-value pairs in the same sorted
    /// order. The comparator and level generator are both cloned.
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
        let mut new_map = Self {
            head: new_head,
            tail: None,
            len: self.len,
            comparator: self.comparator.clone(),
            generator: self.generator.clone(),
        };

        if self.is_empty() {
            return new_map;
        }

        // Walk self's sequential next chain, cloning each node at the same
        // tower height. insert_after wires the prev/next chain; rebuild()
        // will wire all skip links in a single subsequent pass.
        //
        // SAFETY: self.head is a valid, live head sentinel. Every src_nn is a
        // live data node owned by self. new_head / prev_nn are exclusively
        // owned by new_map and have no other live references.
        let tail = unsafe {
            let mut prev_nn = new_head;
            let mut src_opt = self.head.as_ref().next();

            while let Some(src_nn) = src_opt {
                let src_node = src_nn.as_ref();
                let height = src_node.level();
                let kv = src_node.value().expect("data node has a value").clone();
                // insert_after requires the inserted node to be detached;
                // Node::with_value creates a detached node (prev=None, next=None,
                // all links=None).
                prev_nn = Node::insert_after(prev_nn, Node::with_value(height, kv));
                src_opt = src_node.next();
            }

            Node::rebuild(new_head)
        };
        new_map.tail = tail;

        new_map
    }
}

// MARK: PartialEq / Eq

impl<
    K: PartialEq,
    V: PartialEq,
    C1: Comparator<K>,
    C2: Comparator<K>,
    G1: LevelGenerator,
    G2: LevelGenerator,
    const N: usize,
> PartialEq<SkipMap<K, V, N, C2, G2>> for SkipMap<K, V, N, C1, G1>
{
    /// Returns `true` if both maps have the same length and all corresponding
    /// key-value pairs compare equal (in ascending key order).
    ///
    /// The comparators (`C1` and `C2`) and level generators do not need to
    /// match.
    ///
    /// # Examples
    ///
               
                                        
       
                                                
                         
                         
       
                                                
                         
                         
       
                         
       
                         
                         
           
    #[inline]
    fn eq(&self, other: &SkipMap<K, V, N, C2, G2>) -> bool {
        self.len() == other.len()
            && self
                .iter()
                .zip(other.iter())
                .all(|((ak, av), (bk, bv))| ak == bk && av == bv)
    }
}

impl<K: Eq, V: Eq, C: Comparator<K>, G: LevelGenerator, const N: usize> Eq
    for SkipMap<K, V, N, C, G>
{
}

// MARK: PartialOrd / Ord

impl<K: PartialOrd, V: PartialOrd, C: Comparator<K>, G: LevelGenerator, const N: usize> PartialOrd
    for SkipMap<K, V, N, C, G>
{
    /// Compares two maps lexicographically by key-value pairs in sorted order.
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

impl<K: Ord, V: Ord, C: Comparator<K>, G: LevelGenerator, const N: usize> Ord
    for SkipMap<K, V, N, C, G>
{
    /// Compares two maps lexicographically by key-value pairs in sorted order.
    ///
    /// # Examples
    ///
               
                                        
       
                                               
                        
                                               
                        
                                                        
           
    #[inline]
    fn cmp(&self, other: &Self) -> Ordering {
        self.iter().cmp(other.iter())
    }
}

// MARK: Hash

impl<K: Hash, V: Hash, C: Comparator<K>, G: LevelGenerator, const N: usize> Hash
    for SkipMap<K, V, N, C, G>
{
    /// Hashes the length followed by each key-value pair in sorted order.
    ///
    /// Two maps with the same entries in the same sorted order produce
    /// identical hashes. Maps that compare equal via [`PartialEq`] will
    /// always produce the same hash.
    ///
    /// # Examples
    ///
               
                                       
                                                      
                                        
       
                                               
                                             
                               
                      
         
       
                                               
                        
                        
       
                                               
                        
                        
       
                                                                          
                                             
           
    #[inline]
    fn hash<H: Hasher>(&self, state: &mut H) {
        self.len().hash(state);
        for (k, v) in self {
            k.hash(state);
            v.hash(state);
        }
    }
}

// MARK: Extend

impl<K, V, C: Comparator<K>, G: LevelGenerator, const N: usize> Extend<(K, V)>
    for SkipMap<K, V, N, C, G>
{
    /// Inserts all key-value pairs from `iter` into the map.
    ///
    /// Each pair is inserted at its sorted key position. When a key already
    /// exists, the existing value is replaced with the new value.
    ///
    /// # Examples
    ///
               
                                        
       
                                                  
                                                   
       
                                                           
                                    
       
                                                                      
                                     
                                                  
           
    #[inline]
    fn extend<I: IntoIterator<Item = (K, V)>>(&mut self, iter: I) {
        for (k, v) in iter {
            self.insert(k, v);
        }
    }
}

impl<'a, K: Copy + 'a, V: Copy + 'a, C: Comparator<K>, G: LevelGenerator, const N: usize>
    Extend<(&'a K, &'a V)> for SkipMap<K, V, N, C, G>
{
    /// Copies all key-value reference pairs from `iter` and inserts them into
    /// the map.
    ///
    /// This is a convenience overload for iterators that yield `(&K, &V)` when
    /// both `K` and `V` implement [`Copy`]. When a key already exists, the
    /// existing value is replaced.
    ///
    /// # Examples
    ///
               
                                        
       
                                                 
                                                
                                                      
       
                                 
                                           
           
    #[inline]
    fn extend<I: IntoIterator<Item = (&'a K, &'a V)>>(&mut self, iter: I) {
        self.extend(iter.into_iter().map(|(&k, &v)| (k, v)));
    }
}

// MARK: FromIterator

impl<K, V, C: Comparator<K> + Default, G: LevelGenerator + Default, const N: usize>
    FromIterator<(K, V)> for SkipMap<K, V, N, C, G>
{
    /// Creates a map from an iterator of key-value pairs.
    ///
    /// Pairs are inserted in their sorted key order regardless of the
    /// iteration order of the source. The map uses the default comparator and
    /// level generator for the type parameters `C` and `G`.
    ///
    /// # Examples
    ///
               
                                        
       
                                                   
                                                                  
                                                           
                                    
           
    #[inline]
    fn from_iter<I: IntoIterator<Item = (K, V)>>(iter: I) -> Self {
        let mut collected_map = Self::with_comparator_and_level_generator(C::default(), G::default());
        collected_map.extend(iter);
        collected_map
    }
}

impl<K, V, C: Comparator<K> + Default, G: LevelGenerator + Default, const N: usize, const M: usize>
    From<[(K, V); M]> for SkipMap<K, V, N, C, G>
{
    /// Creates a map from a fixed-size array of key-value pairs.
    ///
    /// # Examples
    ///
               
                                        
       
                                                                             
                                 
                                            
           
    #[inline]
    fn from(arr: [(K, V); M]) -> Self {
        arr.into_iter().collect()
    }
}

impl<K, V, C: Comparator<K> + Default, G: LevelGenerator + Default, const N: usize>
    From<Vec<(K, V)>> for SkipMap<K, V, N, C, G>
{
    /// Creates a map from a `Vec` of key-value pairs, consuming it.
    ///
    /// # Examples
    ///
               
                                        
       
                                                                       
                                 
                                            
           
    #[inline]
    fn from(vec: Vec<(K, V)>) -> Self {
        vec.into_iter().collect()
    }
}

            
           
                                   
                                                  

                                                  

                              
                                        

                                           
                                         
                           
                  
     

                  

           
                      
                                             
                                             
     

           
                       
                                                  
                           
                                                      
     

           
                                      
                                                  
                           
                           
                           
                                                                      
     

                  

           
                      
                                             
                                 
                                   
     

           
                         
                                                  
                           
                           
                           
                                 
                                                                                   
                                                        
     

           
                               
                                                 
                            
                            
                                     
                               
                                 
                                    
     

           
                                     
                                                
                                                                                
                           
                           
                           
                                 
                                                              
                                    
     

                           

           
                        
                                           
                                           
                         
     

           
                          
                                                
                         
                         
                                                
                         
                         
                         
     

           
                               
                                               
                        
                                           
                         
     

           
                              
                                               
                        
                                               
                        
                         
     

           
                            
                                               
                        
                                               
                        
                         
     

                 

           
                                
                                           
                                           
                                             
     

           
                                
                                               
                        
                        
                                               
                        
                        
                                             
     

           
                                             
                                               
                        
                                               
                        
                                             
     

                   

           
                             
                                                  
                                                   
                                                           
                                    
     

           
                           
                                                 
                                                
                                                      
                                 
                                           
     

           
                                         
                                                  
                             
                                 
                                              
                                 
     

                         

           
                          
                                                                   
                                
     

           
                           
                                                   
                                                                  
                                                           
                                    
     

           
                                        
                                                  
                                                                  
                                 
                                                 
     
 
