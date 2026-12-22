use std::{sync::Arc, time::Duration};

pub struct Statis {
    _rt: std::thread::JoinHandle<()>,
    sum: Arc<std::sync::atomic::AtomicU64>,
}

impl Statis {
    pub fn new<P: Fn(u64) + Send + 'static>(print: P) -> Self {
        let sum = Arc::new(std::sync::atomic::AtomicU64::new(0));
        let sum_clone = sum.clone();
        let rt = std::thread::spawn(move || loop {
            std::thread::sleep(Duration::from_millis(1000));
            let v = sum_clone.fetch_and(0, std::sync::atomic::Ordering::SeqCst);
            if v > 0 {
                print(v);
            }
        });
        Self { _rt: rt, sum }
    }

    pub fn add(&self) {
        _ = self.sum.fetch_add(1, std::sync::atomic::Ordering::SeqCst);
    }
}

impl Drop for Statis {
    fn drop(&mut self) {}
}

       
           
                                                             
                                                                                         

                                    
                                
                                
         
       
                                     
                                
                                
         
       
                                     
                                
                                
         
       

              
               
               
 
