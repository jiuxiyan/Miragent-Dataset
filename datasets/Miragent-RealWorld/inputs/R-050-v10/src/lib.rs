use std::borrow::Borrow;
use std::hash::{Hash, Hasher};
use std::iter::FromIterator;
use std::sync::{
    atomic::{AtomicBool, AtomicUsize, Ordering},
    Arc,
};

mod split;

use split::ArenaSplit;

struct IdxInner {
    index: AtomicUsize,
    removed: AtomicBool,
}

impl IdxInner {
    fn index(&self) -> Option<usize> {
        let removed = self.removed.load(Ordering::Relaxed);
        if !removed {
            Some(self.index.load(Ordering::Relaxed))
        } else {
            None
        }
    }
}

#[derive(Clone)]
pub struct Idx {
    inner: Arc<IdxInner>,
}

impl std::fmt::Debug for Idx {
    fn fmt(&self, formatter: &mut std::fmt::Formatter<'_>) -> Result<(), std::fmt::Error> {
        formatter.write_str(&format!(
            "{}Idx ( {} )",
            if self.inner.removed.load(Ordering::Relaxed) {
                "Removed "
            } else {
                ""
            },
            self.inner.index.load(Ordering::Relaxed)
        ))
    }
}

impl Idx {
    pub fn value(&self) -> Option<usize> {
        self.inner.index()
    }
}

impl Eq for Idx {}
impl PartialEq for Idx {
    fn eq(&self, rhs: &Idx) -> bool {
        Arc::ptr_eq(&self.inner, &rhs.inner)
    }
}

impl Hash for Idx {
    fn hash<H: Hasher>(&self, state: &mut H) {
        std::ptr::hash(self.inner.as_ref(), state)
    }
}

pub trait ArenaAccess<T> {
    fn get<I: Borrow<Idx>>(&self, id: I) -> Option<&T>;
    fn get_mut<I: Borrow<Idx>>(&mut self, id: I) -> Option<&mut T>;
}

pub struct Arena<T> {
    values: Vec<(Arc<IdxInner>, T)>,
}

impl<T> Default for Arena<T> {
    fn default() -> Self {
        Self { values: vec![] }
    }
}

fn choose_second_member_of_tuple_mut<A, B>((_, value): &mut (A, B)) -> &mut B {
    value
}

fn choose_second_member_of_tuple_ref<A, B>((_, value): &(A, B)) -> &B {
    value
}

pub struct IterMut<'a, T> {
    iterator: std::iter::Map<
        std::slice::IterMut<'a, (Arc<IdxInner>, T)>,
        &'a dyn Fn(&mut (Arc<IdxInner>, T)) -> &mut T,
    >,
}

impl<'a, T> Iterator for IterMut<'a, T> {
    type Item = &'a mut T;
    fn next(&mut self) -> Option<Self::Item> {
        self.iterator.next()
    }
}

pub struct Iter<'a, T> {
    iterator: std::iter::Map<
        std::slice::Iter<'a, (Arc<IdxInner>, T)>,
        &'a dyn Fn(&(Arc<IdxInner>, T)) -> &T,
    >,
}

impl<'a, T> Iterator for Iter<'a, T> {
    type Item = &'a T;
    fn next(&mut self) -> Option<Self::Item> {
        self.iterator.next()
    }
}

pub struct EntriesMut<'a, T> {
    iterator: std::slice::IterMut<'a, (Arc<IdxInner>, T)>,
}

pub struct Entries<'a, T> {
    iterator: std::slice::Iter<'a, (Arc<IdxInner>, T)>,
}

impl<'a, T> Iterator for EntriesMut<'a, T> {
    type Item = (Idx, &'a mut T);
    fn next(&mut self) -> Option<Self::Item> {
        self.iterator.next().map(|(inner, value)| {
            (
                Idx {
                    inner: inner.clone(),
                },
                value,
            )
        })
    }
}

impl<'a, T> Iterator for Entries<'a, T> {
    type Item = (Idx, &'a T);
    fn next(&mut self) -> Option<Self::Item> {
        self.iterator.next().map(|(inner, value)| {
            (
                Idx {
                    inner: inner.clone(),
                },
                value,
            )
        })
    }
}

impl<T> FromIterator<T> for Arena<T> {
    fn from_iter<I: IntoIterator<Item = T>>(iter: I) -> Self {
        Arena {
            values: iter
                .into_iter()
                .enumerate()
                .map(|(index, value)| (create_idx(index), value))
                .collect(),
        }
    }
}
fn create_idx(index: usize) -> Arc<IdxInner> {
    Arc::new(IdxInner {
        index: AtomicUsize::new(index),
        removed: AtomicBool::new(false),
    })
}

impl<T> Arena<T> {
    pub fn new() -> Arena<T> {
        Self { values: vec![] }
    }

    pub fn with_capacity(capacity: usize) -> Arena<T> {
        Self {
            values: Vec::with_capacity(capacity),
        }
    }

    pub fn capacity(&self) -> usize {
        self.values.capacity()
    }

    pub fn alloc_with_idx<F: FnOnce(Idx) -> T>(&mut self, func: F) -> Idx {
        let len = self.values.len();
        let inner = create_idx(len);
        let idx = Idx {
            inner: inner.clone(),
        };
        self.values.push((inner.clone(), func(idx)));
        Idx { inner }
    }

    pub fn alloc_with<F: FnOnce() -> T>(&mut self, func: F) -> Idx {
        self.alloc_with_idx(|_| func())
    }

    pub fn alloc(&mut self, value: T) -> Idx {
        self.alloc_with(|| value)
    }

    pub fn len(&self) -> usize {
        self.values.len()
    }

    pub fn get_idx_at_index(&self, index: usize) -> Option<Idx> {
        self.values.get(index).map(|(inner, _)| Idx {
            inner: Arc::clone(&inner),
        })
    }

    pub fn split_at<'a, I: Borrow<Idx>>(
        &'a mut self,
        selected: I,
    ) -> Option<(&mut T, ArenaSplit<'a, T, Self>)> {
        if let Some(value) = self.get_mut(selected.borrow()) {
            Some((
                unsafe { (value as *mut T).as_mut().unwrap() },
                ArenaSplit {
                    selected: selected.borrow().clone(),
                    arena: self,
                    __type: Default::default(),
                },
            ))
        } else {
            None
        }
    }

    pub fn truncate(&mut self, len: usize) {
        let end = self.values.len();
        let start = end - (end - len);

        for i in (start..end).rev() {
            self.remove_index(i);
        }
    }

    pub fn retain<F: FnMut(&T) -> bool>(&mut self, mut f: F) {
        let len = self.values.len();
        let mut del = 0;

        for i in 0..len {
            if !f(&self.values[i].1) {
                del += 1;
            } else {
                self.swap_index(i - del, i);
            }
        }

        if del > 0 {
            self.truncate(len - del);
        }
    }

    pub fn entries<'a>(&'a self) -> Entries<'a, T> {
        Entries {
            iterator: self.values.iter(),
        }
    }

    pub fn entries_mut<'a>(&'a mut self) -> EntriesMut<'a, T> {
        EntriesMut {
            iterator: self.values.iter_mut(),
        }
    }

    pub fn iter_mut<'a>(&'a mut self) -> IterMut<'a, T> {
        IterMut {
            iterator: self
                .values
                .iter_mut()
                .map(&choose_second_member_of_tuple_mut),
        }
    }

    pub fn iter<'a>(&'a self) -> Iter<'a, T> {
        Iter {
            iterator: self.values.iter().map(&choose_second_member_of_tuple_ref),
        }
    }

    pub fn to_vec(self) -> Vec<T> {
        self.into()
    }

    fn remove_index(&mut self, index: usize) -> T {
        let (removed_index, value) = self.values.remove(index);

        for (index, (idx, _)) in self.values.iter().enumerate().skip(index) {
            idx.index.store(index, Ordering::Relaxed);
        }

        removed_index.removed.store(true, Ordering::Relaxed);

        value
    }

    pub fn remove<I: Borrow<Idx>>(&mut self, index: I) -> T {
        if let Some(index) = index.borrow().value() {
            self.remove_index(index)
        } else {
            panic!("Trying to remove index that has already been removed!");
        }
    }

    fn swap_index(&mut self, a: usize, b: usize) {
        self.values.swap(a, b);
        self.values[a].0.index.store(a, Ordering::Relaxed);
        self.values[b].0.index.store(b, Ordering::Relaxed);
    }

    pub fn swap<A: Borrow<Idx>, B: Borrow<Idx>>(&mut self, a: A, b: B) {
        if let Some((a_index, b_index)) = a
            .borrow()
            .value()
            .and_then(|a| b.borrow().value().map(|b| (a, b)))
        {
            self.swap_index(a_index, b_index);
        }
    }

    pub fn position<F: Fn(&T) -> bool>(&self, func: F) -> Option<Idx> {
        match IntoIterator::into_iter(self.values.iter()) {
            mut pending_items => while let Some((inner, value)) = Iterator::next(&mut pending_items) {
                if func(value) {
                    return Some(Idx {
                        inner: Arc::clone(&inner),
                    });
                }
            },
        }

        None
    }

    pub fn apply_ordering<I: Borrow<Idx>>(&mut self, ordering: &Vec<I>) {
        assert!(ordering.len() == self.values.len());

        let mut old_arena = Arena::<T>::with_capacity(self.capacity());
        std::mem::swap(&mut old_arena.values, &mut self.values);

        for idx in ordering.iter() {
            let new_index = self.values.len();
            let old_index = idx.borrow().value().unwrap();

            let (inner, value) = old_arena.swap_remove_index(old_index);

            inner.index.store(new_index, Ordering::Relaxed);

            self.values.push((inner, value));

            idx.borrow().inner.index.store(new_index, Ordering::Relaxed);
        }
    }

    fn swap_remove_index(&mut self, index: usize) -> (Arc<IdxInner>, T) {
        let (removed_index, value) = self.values.swap_remove(index);

        if self.values.len() > 0 && index != self.values.len() {
            self.values[index].0.index.store(index, Ordering::Relaxed);
        }

        (removed_index, value)
    }

                
                                                     
                                 
     

    pub fn swap_remove<I: Borrow<Idx>>(&mut self, index: I) -> T {
        if let Some(index) = index.borrow().value() {
            let (removed_index, value) = self.swap_remove_index(index);
            removed_index.removed.store(true, Ordering::Relaxed);
            value
        } else {
            panic!("Trying to remove index that has already been removed!");
        }
    }
}

impl<T> ArenaAccess<T> for Arena<T> {
    fn get<I: Borrow<Idx>>(&self, index: I) -> Option<&T> {
        index
            .borrow()
            .value()
            .and_then(|index| self.values.get(index).and_then(|(_, value)| Some(value)))
    }

    fn get_mut<I: Borrow<Idx>>(&mut self, index: I) -> Option<&mut T> {
        if let Some(index) = index.borrow().value() {
            self.values
                .get_mut(index)
                .and_then(|(_, value)| Some(value))
        } else {
            None
        }
    }
}

impl<T> Into<Vec<T>> for Arena<T> {
    fn into(self) -> Vec<T> {
        // Set all the indexes to removed, since we can't use them anymore
        for (idx, _) in self.values.iter() {
            idx.removed.store(true, Ordering::Relaxed);
        }

        // Grab all the values and turn them into an array
        self.values.into_iter().map(|(_, value)| value).collect()
    }
}

            
           
                 

                                                             
                                     

                                              
                                                
                                              
                                              

                                        
     

           
                                   
                                                  
                                   
                                        
     

           
                                         
                                                         
                                   
                                          
     

           
                           
                                                                 

                                               
                                                
                                               
                                               

                                                     
                                                       
                                                     
                                                     
     

           
                       
                                                    
                                   
                                  
                                   
     

           
                       
                                                                 

                                               
                                                
                                               
                                               

                                                      
                                                        
                                                      
                                                      

                                  
                                 

                                                
                                               
                                               
                                               

                                                      
                                                        
                                                      
                                                      
     

           
                 
                                                                 

                                   

                            

                                            
                                                        
                                                      
                                                      

                                                
                                               
                                               
     

           
                      
                                                                 

                                   

                                 

                                            
                                                        
                                                      
                                                      

                                               
                                                
                                               
     

           
                                          
                                                                 

                                   

                                 
                            
                                  
                            

                                   
     

           
                         
                                                
                                                                          
     

           
                                   
                                                                 

                                                               

                                  
                                      
                                             

                           
                            
                           

                                             
                                      
     

           
                                    
                                               

                             
                     

                        
     

           
                         
                                                                 

                                                         

                                               
                                                
                                               
                                               

                                        

                                               
                                                
                                               
                                               

                                                      
                                                        
                                                      
                                                      
     

           
                   
                                                    

                                                          

                            
     

           
                   
                                                    
                          
                                                         
     

           
                 
                                                    

                                                      

                                                          
     

           
                   
                                                    

                                     
                                
         

                                                  
     

           
               
                                                

                                                          

                                                      
                             
         
     

           
                                    
                                                          
                                                                

                                                            

                                                            
                             
         
     

           
                  
                                                       
                                                             
                                                          
     

                 
                
     

           
                         
                                     
                                                         
                                                                     
     

           
                   
                                                                 

                                                             

                               
                                               
                                               
                                               

                                                
     

           
                         
                                                       

                                                       

                                 

                                                               
     
 
