use std::{sync::Arc, thread::JoinHandle, time::Duration};

// use crossbeam::channel::{Receiver, bounded};

use kanal::{bounded, Receiver};

use crate::vec::SyncVec;

pub struct CachePackage<T: Default> {
    list: Arc<SyncVec<T>>,
    receiver_index: Receiver<usize>,
    _thread_join: JoinHandle<()>,
}

impl<T: Default + 'static> CachePackage<T> {
    pub fn new(cap: usize, mem_size: usize) -> Self {
        let mut index: usize = 0;
        let list = Arc::new(SyncVec::new());
        let list_c = list.clone();
        let (tx, rx) = bounded(cap);
        // let (tx, rx) = crossbeam::channel::bounded(cap);
        debug!("cache_package mem_size: {} kb", mem_size / 1024);
        let _thread_join = std::thread::Builder::new()
            .stack_size(mem_size)
            .spawn(move || loop {
                let v = T::default();
                list_c.push(v);
                if let Err(_e) = tx.try_send(index) {
                    // error!("cache_package tx.send error: {_e}");
                    std::thread::sleep(std::time::Duration::from_secs(1));
                } else {
                    index += 1;
                }
            })
            .unwrap();
        Self {
            list,
            receiver_index: rx,
            _thread_join,
        }
    }

    #[inline(always)]
    pub fn next(&self) -> &T {
        self.receiver_index
            .try_recv()
            .map(|i| match i {
                Some(i) => &self.list[i],
                None => {
                    warn!("cache_package.try_recv None");
                    self.list.push_return(T::default())
                }
            })
            .unwrap_or_else(|_e| {
                warn!("cache_package.try_recv error: {_e}");
                self.list.push_return(T::default())
            })
    }
}

  
          

                                                                                                                    
                         
                                        
                                                                                                                            

                                     
                                                            
              
     

           
                           
                                   
                                           
                       
                                       
                                                           

                                 
                                                               

                                   
                                                          
                                                    
                                                  
                                                  
                                                   
                 

                                                                                          
              
                     
                   
                      
     
 
  
