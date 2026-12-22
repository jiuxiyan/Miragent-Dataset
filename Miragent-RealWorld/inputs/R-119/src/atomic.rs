                                                                   
                                                        
                                      

                                                                                    
   
                                                                                 
                                                                                          
                                                                 
                                                                           

extern crate arc_swap;

use arc_swap::{ArcSwap, Guard};
use std::ops::Deref;
use std::sync::{Arc, LockResult, Mutex, MutexGuard, PoisonError};

use crate::{GuestAddressSpace, GuestMemory};

                                                                    
   
                                                                                          
                                                                                     
                                                                                        
                                                                                        
                                                                                   
#[derive(Clone, Debug)]
pub struct GuestMemoryAtomic<M: GuestMemory> {
                                                                               
                                                                                         
                                                                                      
                                                                             
                                                          
    inner: Arc<(ArcSwap<M>, Mutex<()>)>,
}

impl<M: GuestMemory> From<Arc<M>> for GuestMemoryAtomic<M> {
                                                                                
                                                  
    fn from(map: Arc<M>) -> Self {
        let inner = (ArcSwap::new(map), Mutex::new(()));
        GuestMemoryAtomic {
            inner: Arc::new(inner),
        }
    }
}

impl<M: GuestMemory> GuestMemoryAtomic<M> {
                                                                                
                                
    pub fn new(map: M) -> Self {
        Arc::new(map).into()
    }

    fn load(&self) -> Guard<Arc<M>> {
        self.inner.0.load()
    }

                                                                                   
                                                                             
                                                                            
                                                                           
                                                                     
    pub fn lock(&self) -> LockResult<GuestMemoryExclusiveGuard<M>> {
        match self.inner.1.lock() {
            Ok(guard) => Ok(GuestMemoryExclusiveGuard {
                parent: self,
                _guard: guard,
            }),
            Err(err) => Err(PoisonError::new(GuestMemoryExclusiveGuard {
                parent: self,
                _guard: err.into_inner(),
            })),
        }
    }
}

impl<M: GuestMemory> GuestAddressSpace for GuestMemoryAtomic<M> {
    type T = GuestMemoryLoadGuard<M>;
    type M = M;

    fn memory(&self) -> Self::T {
        GuestMemoryLoadGuard { guard: self.load() }
    }
}

                                                                          
                                                                     
                                                                       
                  
#[derive(Debug)]
pub struct GuestMemoryLoadGuard<M: GuestMemory> {
    guard: Guard<Arc<M>>,
}

impl<M: GuestMemory> GuestMemoryLoadGuard<M> {
                                                                      
                                                                        
                                                                       
                                                                      
                                                                 
    pub fn into_inner(self) -> Arc<M> {
        Guard::into_inner(self.guard)
    }
}

impl<M: GuestMemory> Clone for GuestMemoryLoadGuard<M> {
    fn clone(&self) -> Self {
        GuestMemoryLoadGuard {
            guard: Guard::from_inner(Arc::clone(&*self.guard)),
        }
    }
}

impl<M: GuestMemory> Deref for GuestMemoryLoadGuard<M> {
    type Target = M;

    fn deref(&self) -> &Self::Target {
        &self.guard
    }
}

                                                                            
                                                                             
                                                             
                                               
pub struct GuestMemoryExclusiveGuard<'a, M: GuestMemory> {
    parent: &'a GuestMemoryAtomic<M>,
    _guard: MutexGuard<'a, ()>,
}

impl<M: GuestMemory> GuestMemoryExclusiveGuard<'_, M> {
                                                                                
                                                                            
                                  
    pub fn replace(self, map: M) {
        self.parent.inner.0.store(Arc::new(map))
    }
}

            
                                
           
                 
                                                                                      

                                                      
                                                      
                                                                    

           
                             
                                
                           
                                             
                                                
          
                                              
                                                                  
                                                 
                              

                                  
                                                                
         

                                  
                                                                                
         
                                              
                                         
                                                                 
                                                                  

                       
                   
                                
                                                   

                                    
                                   
                                                                
         
                                          
                                                                  
                                                                   

                       
                   
                                
                                                   

                                 
                                   
                                                                
         
                                          
                                                                  
                                                                   
     

           
                           
                                
                           
                                             
                                                
          
                                                                  
                                                 
                   
                                     
                                 
          
                                         
     

           
                              
                                 
                           
                                             
                                                   
          
                                                                                
                                                          
                                   
                                              

         
                                           
                                                  
                                
                                                                                            
                              
              
                                                               
                                
                                                                                            
                              
              
                                                               
                                
                                                                                            
                              
              
                                                               
                                
                                                                                            
                              
              
                                                     
                                   
         

                                              
                              
                                         
     
 
