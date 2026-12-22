             
   
                                                                         
   
                                                                             
                                                                         
                                                                               
                                                                       
                                                                              
                                                                      
                                                                
                                                                         
                                                                                
              
   
                                
   
                                                      
                                                           
                                                  
                                                                             
                        
                                                     
#![warn(missing_docs)]
#![cfg_attr(not(test), no_std)]
extern crate alloc;

use core::{mem, slice, fmt};
use core::borrow::Borrow;
use core::num::NonZeroU32;
use core::iter::FromIterator;
use core::cell::Cell;
use core::hash::{Hash, Hasher};
use core::ops::Index;

pub mod compact;

pub use compact::Vec;
                       

#[inline]
fn hash_key<H: Hash>(hash: H) -> u64 {
                                                  
                                                        
    let mut hasher = ahash::AHasher::default();

    hash.hash(&mut hasher);

    hasher.finish()
}

#[derive(Clone)]
struct Node<K, V> {
          
    pub key: K,

                      
    pub hash: u64,

                    
    pub value: V,

                                                                            
                                
    pub left: Cell<Option<NonZeroU32>>,

                                                                           
                                                                        
                                   
    pub right: Cell<Option<NonZeroU32>>,
}

impl<K, V> fmt::Debug for Node<K, V>
where
    K: fmt::Debug,
    V: fmt::Debug,
{
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        fmt::Debug::fmt(&(&self.key, &self.value, self.left.get(), self.right.get()), f)
    }
}

impl<K, V> PartialEq for Node<K, V>
where
    K: PartialEq,
    V: PartialEq,
{
    fn eq(&self, other: &Self) -> bool {
        self.hash == other.hash &&
        self.key == other.key &&
        self.value == other.value
    }
}

impl<K, V> Node<K, V> {
    #[inline]
    const fn new(key: K, value: V, hash: u64) -> Self {
        Node {
            key,
            hash,
            value,
            left: Cell::new(None),
            right: Cell::new(None),
        }
    }
}

                                                                       
                                    
unsafe impl<K: Sync, V: Sync> Sync for Node<K, V> {}

                                                                                   
                                                                             
                                                                          
#[derive(Debug, Clone)]
pub struct Map<K, V> {
    store: Vec<Node<K, V>>
}

enum FindResult<'find> {
    Hit(usize),
    Miss(Option<&'find Cell<Option<NonZeroU32>>>),
}

use FindResult::*;

impl<K, V> Map<K, V>
where
    K: Hash + Eq,
{
                           
    #[inline]
    pub fn new() -> Self {
        Map {
            store: Vec::new()
        }
    }

                                            
    #[inline]
    pub fn with_capacity(capacity: usize) -> Self {
        Map {
            store: Vec::with_capacity(capacity)
        }
    }

                                              
       
                                                                     
       
                                                                               
                                                                           
                                                       
       
                  
       
               
                         
       
                                 
                                              
                                          
       
                            
                                                   
                                  
           
    pub fn insert(&mut self, key: K, value: V) -> Option<V> {
        let hash = hash_key(&key);

        match self.find(&key, hash) {
            Hit(idx) => unsafe {
                let slot = &mut self.store.get_unchecked_mut(idx).value;

                Some(core::mem::replace(slot, value))
            },
            Miss(parent) => {
                if let Some(parent) = parent {
                    parent.set(NonZeroU32::new(self.store.len() as u32));
                }

                self.store.push(Node::new(key, value, hash));

                None
            },
        }
    }

                                                                  
       
                                                                              
                                                                    
       
                  
       
               
                         
       
                                 
                           
                                            
                                      
           
    pub fn get<Q>(&self, key: &Q) -> Option<&V>
    where
        K: Borrow<Q>,
        Q: Hash + Eq + ?Sized,
    {
        let hash = hash_key(key);

        match self.find(key, hash) {
            Hit(idx) => Some(unsafe { &self.store.get_unchecked(idx).value }),
            Miss(_) => None,
        }
    }

                                                                         
       
                                                                              
                                                                    
       
                  
       
               
                         
       
                                 
                           
                                               
                                                
           
    pub fn contains_key<Q>(&self, key: &Q) -> bool
    where
        K: Borrow<Q>,
        Q: Hash + Eq + ?Sized,
    {
        let hash = hash_key(key);

        match self.find(key, hash) {
            Hit(_) => true,
            Miss(_) => false,
        }
    }

                                                                          
       
                                                                               
                                                               
       
                  
       
               
                         
       
                                 
                           
                                          
                     
         
                                 
           
    pub fn get_mut<Q>(&mut self, key: &Q) -> Option<&mut V>
    where
        K: Borrow<Q>,
        Q: Hash + Eq + ?Sized,
    {
        let hash = hash_key(key);

        match self.find(key, hash) {
            Hit(idx) => Some(unsafe { &mut self.store.get_unchecked_mut(idx).value }),
            Miss(_) => None,
        }
    }

                                                                       
                              
                                   
    pub fn get_or_insert<F>(&mut self, key: K, fill: F) -> &mut V
    where
        F: FnOnce() -> V,
    {
        let key = key.into();
        let hash = hash_key(&key);

        match self.find(&key, hash) {
            Hit(idx) => &mut self.store[idx].value,
            Miss(parent) => {
                let idx = self.store.len();

                if let Some(parent) = parent {
                    parent.set(NonZeroU32::new(self.store.len() as u32));
                }

                self.store.push(Node::new(key, fill(), hash));

                &mut self.store[idx].value
            },
        }
    }

                                                                             
                                  
       
                                                                              
                                                                    
       
                  
       
               
                         
       
                                 
                           
                                              
                                         
           
    pub fn remove<Q>(&mut self, key: &Q) -> Option<V>
    where
        K: Borrow<Q>,
        Q: Hash + Eq + ?Sized,
    {
        let hash = hash_key(key);

        let index = match self.find(key, hash) {
            Hit(idx) => idx,
            Miss(_) => return None,
        };

                                                                          
                       
        let mut removed = None;
        let capacity = self.store.len();
        let old = mem::replace(&mut self.store, Vec::with_capacity(capacity));

        for (i, Node { key, value, hash, .. }) in old.into_iter().enumerate() {
            if i == index {
                                                                          
                                                   
                removed = Some(value);
            } else {
                                                                   
                if let Miss(Some(parent)) = self.find(key.borrow(), hash) {
                    parent.set(NonZeroU32::new(self.store.len() as u32));
                }

                self.store.push(Node::new(key, value, hash));
            }
        }

        removed
    }

                                                  
    #[inline]
    pub fn len(&self) -> usize {
        self.store.len()
    }

                                                       
    #[inline]
    pub fn is_empty(&self) -> bool {
        self.store.is_empty()
    }

                                                                                           
    #[inline]
    pub fn clear(&mut self) {
        self.store.clear();
    }

    #[inline]
    fn find<Q: ?Sized>(&self, key: &Q, hash: u64) -> FindResult
    where
        K: Borrow<Q>,
        Q: Eq,
    {
        if self.len() == 0 {
            return Miss(None);
        }

        let mut idx = 0;

        loop {
            let node = unsafe { self.store.get_unchecked(idx) };

            if hash == node.hash && key == node.key.borrow() {
                return Hit(idx);
            } else if hash < node.hash {
                match node.left.get() {
                    Some(i) => idx = i.get() as usize,
                    None => return Miss(Some(&node.left)),
                }
            } else {
                match node.right.get() {
                    Some(i) => idx = i.get() as usize,
                    None => return Miss(Some(&node.right)),
                }
            }
        }
    }

                                                                    
                                                
       
                  
       
               
                         
       
                                 
                           
                           
                           
       
                                                   
       
                   
                    
              
                           
                           
                           
              
          
           
    #[inline]
    pub fn iter(&self) -> Iter<K, V> {
        Iter {
            inner: self.store.iter()
        }
    }

                                                                         
                                                                      
                     
       
                  
       
               
                         
       
                                 
                           
                           
                           
       
                            
                                        
                      
         
       
                                      
                                                   
       
                   
                    
              
                           
                           
                           
              
          
           
    #[inline]
    pub fn iter_mut(&mut self) -> IterMut<K, V> {
        IterMut {
            inner: self.store.iter_mut()
        }
    }
}

impl<K, Q: ?Sized, V> Index<&Q> for Map<K, V>
where
    K: Eq + Hash + Borrow<Q>,
    Q: Eq + Hash,
{
    type Output = V;

                                                                           
       
                
       
                                                        
    fn index(&self, key: &Q) -> &V {
        self.get(key).expect("Key not found in Map")
    }
}

impl<'json, IK, IV, K, V> FromIterator<(IK, IV)> for Map<K, V>
where
    IK: Into<K>,
    IV: Into<V>,
    K: Hash + Eq,
{
    fn from_iter<I>(iter: I) -> Self
    where
        I: IntoIterator<Item=(IK, IV)>,
    {
        let iter = iter.into_iter();
        let mut map = Map::with_capacity(iter.size_hint().0);

        for (key, value) in iter {
            map.insert(key.into(), value.into());
        }

        map
    }
}

                                                                
                                                               
                         
impl<K, V> PartialEq for Map<K, V>
where
    K: Hash + Eq,
    V: PartialEq,
{
    fn eq(&self, other: &Self) -> bool {
        if self.len() != other.len() {
            return false;
        }

                                                        
        for &Node { ref key, ref value, hash, .. } in self.store.iter() {
            if let Hit(idx) = other.find(key, hash) {
                if &other.store[idx].value == value {
                    continue;
                }
            }

            return false;
        }

        true
    }
}

                                            
   
                                                                         
                                                                         
pub struct Iter<'a, K, V> {
    inner: slice::Iter<'a, Node<K, V>>,
}

                                                   
   
                                                                                 
                                                                         
pub struct IterMut<'a, K, V> {
    inner: slice::IterMut<'a, Node<K, V>>,
}

impl<K, V> Iter<'_, K, V> {
                                                           
    pub fn empty() -> Self {
        Iter {
            inner: [].iter()
        }
    }
}

impl<'i, K, V> Iterator for Iter<'i, K, V> {
    type Item = (&'i K, &'i V);

    #[inline]
    fn next(&mut self) -> Option<Self::Item> {
        self.inner.next().map(|node| (&node.key, &node.value))
    }
}

impl<K, V> DoubleEndedIterator for Iter<'_, K, V> {
    #[inline]
    fn next_back(&mut self) -> Option<Self::Item> {
        self.inner.next_back().map(|node| (&node.key, &node.value))
    }
}

impl<K, V> ExactSizeIterator for Iter<'_, K, V> {
    fn len(&self) -> usize {
        self.inner.len()
    }
}

impl<K, V> IterMut<'_, K, V> {
                                                           
    pub fn empty() -> Self {
        IterMut {
            inner: [].iter_mut()
        }
    }
}

impl<'a, K, V> Iterator for IterMut<'a, K, V> {
    type Item = (&'a K, &'a mut V);

    #[inline]
    fn next(&mut self) -> Option<Self::Item> {
        self.inner.next().map(|node| (&node.key, &mut node.value))
    }
}

impl<K, V> DoubleEndedIterator for IterMut<'_, K, V> {
    #[inline]
    fn next_back(&mut self) -> Option<Self::Item> {
        self.inner.next_back().map(|node| (&node.key, &mut node.value))
    }
}

impl<K, V> ExactSizeIterator for IterMut<'_, K, V> {
    fn len(&self) -> usize {
        self.inner.len()
    }
}

            
           
                   

           
                
                                             

                                         
                                 
                                         
     

           
                 
                                                 

                              

                                              
                                 
                                          
     
 