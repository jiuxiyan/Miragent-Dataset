//! Key-based read and limited mutable access for [`SkipMap`](super::SkipMap).

use super::SkipMap;
use crate::{
    comparator::{Comparator, ComparatorKey},
    level_generator::LevelGenerator,
    node::visitor::{IndexVisitor, OrdIndexVisitor, OrdMutVisitor, OrdVisitor, Visitor},
};

impl<K, V, const N: usize, C: Comparator<K>, G: LevelGenerator> SkipMap<K, V, N, C, G> {
    /// Returns references to the first (smallest-key) key-value pair, or
    /// `None` if the map is empty.
    ///
    /// This operation is `$O(1)$`.
    ///
    /// # Examples
    ///
               
                                        
       
                                                  
                                                
                           
                           
                           
                                                            
           
    #[inline]
    #[must_use]
    pub fn first_key_value(&self) -> Option<(&K, &V)> {
        let kv = self.head_ref().next_as_ref()?.value()?;
        Some((&kv.0, &kv.1))
    }

    /// Returns references to the last (largest-key) key-value pair, or `None`
    /// if the map is empty.
    ///
    /// This operation is `$O(1)$`.
    ///
    /// # Examples
    ///
               
                                        
       
                                                  
                                               
                           
                           
                           
                                                           
           
    #[inline]
    #[must_use]
    pub fn last_key_value(&self) -> Option<(&K, &V)> {
        // SAFETY: self.tail is Some iff len > 0, an invariant maintained by all
        // mutating operations.  The pointer remains valid for the lifetime of
        // &self.
        let kv = unsafe { self.tail?.as_ref() }.value()?;
        Some((&kv.0, &kv.1))
    }

    /// Returns `true` if the map contains any entry with the given key.
    ///
    /// This operation is `$O(\log n)$` on average.
    ///
    /// # Examples
    ///
               
                                        
       
                                                  
                           
                           
       
                                      
                                       
           
    #[inline]
    #[must_use]
    pub fn contains_key<Q>(&self, key: &Q) -> bool
    where
        Q: ?Sized,
        C: ComparatorKey<K, Q>,
    {
        let cmp = |entry: &(K, V), q: &Q| self.comparator.compare_key(&entry.0, q);
        OrdVisitor::new(self.head_ref(), key, cmp)
            .traverse()
            .is_some()
    }

    /// Returns a shared reference to the value for the given key, or `None`
    /// if the key is absent.
    ///
    /// When duplicate keys exist this may return any one of the matching
    /// values.
    ///
    /// This operation is `$O(\log n)$` on average.
    ///
    /// # Examples
    ///
               
                                        
       
                                                  
                           
                           
       
                                            
                                      
           
    #[inline]
    #[must_use]
    pub fn get<Q>(&self, key: &Q) -> Option<&V>
    where
        Q: ?Sized,
        C: ComparatorKey<K, Q>,
    {
        let cmp = |entry: &(K, V), q: &Q| self.comparator.compare_key(&entry.0, q);
        let node = OrdVisitor::new(self.head_ref(), key, cmp).traverse()?;
        Some(&node.value()?.1)
    }

    /// Returns a shared reference to the key-value pair whose key equals
    /// `key`, or `None` if the key is absent.
    ///
    /// When duplicate keys exist this may return any one of the matching
    /// entries.
    ///
    /// This operation is `$O(\log n)$` on average.
    ///
    /// # Examples
    ///
               
                                        
       
                                                  
                           
                           
       
                                                            
                                                
           
    #[inline]
    #[must_use]
    pub fn get_key_value<Q>(&self, key: &Q) -> Option<(&K, &V)>
    where
        Q: ?Sized,
        C: ComparatorKey<K, Q>,
    {
        let cmp = |entry: &(K, V), q: &Q| self.comparator.compare_key(&entry.0, q);
        let node = OrdVisitor::new(self.head_ref(), key, cmp).traverse()?;
        let kv = node.value()?;
        Some((&kv.0, &kv.1))
    }

    /// Returns a mutable reference to the value for the given key, or `None`
    /// if the key is absent.
    ///
    /// Only the *value* may be mutated through this reference; modifying the
    /// key is not possible because doing so could violate the ordering
    /// invariant.
    ///
    /// When duplicate keys exist this may return any one of the matching
    /// entries.
    ///
    /// This operation is `$O(\log n)$` on average.
    ///
    /// # Examples
    ///
               
                                        
       
                                                 
                          
                          
       
                                          
                    
         
                                           
           
    #[inline]
    #[must_use]
    pub fn get_mut<Q>(&mut self, key: &Q) -> Option<&mut V>
    where
        Q: ?Sized,
        C: ComparatorKey<K, Q>,
    {
        let cmp = |entry: &(K, V), q: &Q| self.comparator.compare_key(&entry.0, q);
        let mut visitor = OrdMutVisitor::new(self.head, key, cmp);
        visitor.traverse();
        let (mut current, found, _precursors) = visitor.into_parts();
        if found {
            // SAFETY: `current` is a valid, exclusively-owned node pointer.
            // We only mutate the value component; the key is never touched, so
            // the ordering invariant is preserved.
            unsafe { Some(&mut current.as_mut().value_mut()?.1) }
        } else {
            None
        }
    }

    /// Returns the key-value pair at the given 0-based `index`, or `None` if
    /// `index` is out of bounds.
    ///
    /// This operation is `$O(\log n)$` on average.
    ///
    /// # Examples
    ///
               
                                        
       
                                                  
                           
                           
                           
       
                                                          
                                                          
                                                          
                                              
           
    #[inline]
    #[must_use]
    pub fn get_by_index(&self, index: usize) -> Option<(&K, &V)> {
        if index >= self.len {
            return None;
        }
        let node = IndexVisitor::new(self.head_ref(), index.saturating_add(1)).traverse()?;
        let kv = node.value()?;
        Some((&kv.0, &kv.1))
    }

    /// Returns the 0-based index of the first entry whose key compares equal
    /// to `key`, or `None` if no such entry is present.
    ///
    /// When duplicate keys exist the index of the first occurrence is returned.
    ///
    /// This operation is `$O(\log n)$` on average.
    ///
    /// # Examples
    ///
               
                                        
       
                                                  
                              
                                 
                                 
       
                                           
                                           
                                           
                                        
           
    #[inline]
    #[must_use]
    pub fn rank<Q>(&self, key: &Q) -> Option<usize>
    where
        Q: ?Sized,
        C: ComparatorKey<K, Q>,
    {
        if self.is_empty() {
            return None;
        }
        let cmp = |entry: &(K, V), q: &Q| self.comparator.compare_key(&entry.0, q);
        let mut visitor = OrdIndexVisitor::new(self.head_ref(), key, cmp);
        visitor.traverse();
        visitor.found().then(|| visitor.rank())
    }
}

            
           
                                     

                              
                                        

                            

           
                                
                                              
                                                
     

                                                           
                                                            

                           

           
                               
                                              
                                               
     

                                                          
                                                            

                         

           
                             
                                              
                                       
     

           
                                               
                                            
                                                                                
                                        
     

                

           
                    
                                              
                                      
     

           
                                      
                                            
                                                                                
                                       
     

                          

           
                              
                                              
                                                
     

                    

           
                        
                                                 
                                          
     

           
                                          
                                               
                                                                                
                                           
     

                         

           
                             
                                              
                                              
     

           
                                
                                                  
                           
                           
                           
                                                          
                                                          
                                                          
                                              
     

           
                                     
                                                 
                          
                                              
                                                       
     

           
                                 
                                                 
                        
                                  
         
                                                               
                       
                                    
                                                           
              
         
                                               
     

                 

           
                     
                                             
                                       
     

           
                            
                                                  
                              
                                 
                                 
                                           
                                           
                                           
     

           
                          
                                                  
                           
                           
                                       
                                        
     

           
                                   
                                                 
                          
                          
                                           
                          
                                                           
                                          
     

           
                                          
                                                 
                                  
                             
         
                                      
                                                               
                                                  
                                                                          
         
     

                              

           
                                
                                                           
                                          
                                          
                                               
                                               
                                             
     

           
                                         
                                                           
                                          
                                           
                                              
     

           
                                          
                                                           
                                          
                                          
                                                                                
                                                       
     

           
                                    
                                                           
                                          
                                                          
                                                
                                                 
     

           
                                 
                                                           
                                          
                                           
                                           
                                               
                                                
                                                
                                           
     
 
