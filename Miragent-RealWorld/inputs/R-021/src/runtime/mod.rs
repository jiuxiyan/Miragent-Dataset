                      
   
                                                                         
                                                                         
   
                                                                              
                                                         
                                                                      
                                                                        
   
                                                                                
                                                                                
                                                                                 
                                                                                
   
           
   
                                                                               
         
   
             
                                
                                                 
   
                  
                                                               
                                                                  
   
              
                                                           
   
                                     
                                        
   
                                                                                
                      
                                                               
                                        
                                                  
                                   
                                   
                                                                                  
                                   
                         
                      
   
                                          
                                                                        
                                                                             
                               
                     
                 
               
         
     
       
   
                                                                              
                                                                              
                                                             
   
                                                     
   
             
                                
                                                 
                                
   
                                                         
                             
                                  
   
                              
                           
                                                                      
   
                  
                                                               
   
                                         
                                            
   
                                                                                    
                          
                                                                   
                                            
                                                      
                                       
                                       
                                                                                      
                                       
                             
                          
   
                                              
                                                                            
                                                                                 
                                   
                         
                     
                   
             
          
     
       
   
                             
   
                                                                              
                                                                            
                                          
   
                               
   
                                                                           
                                                                              
                                                                              
                                                                                    
                                             
       
                       
   
                                                           
                                               
              
       
   
                                                                           
                                                                           
   
                                 
   
                                                                              
                                                                               
                          
       
                       
   
                                                           
                                                         
                  
              
       
   
                         
   
                                                                          
                                                                                
                                                                               
                                                                               
                                                                     
   
                                  
   
                                                                               
                                                                                    
          
   
                                                                              
                                                                               
                                                          
   
                        
                        
                                  
                                      
                                              
                                                  
                                                                          
                                                                                
                                                              
                                                                  
                                                                

                           
            
            
          

pub(crate) mod enter;

pub(crate) mod task;

cfg_stats! {
    pub mod stats;
}
cfg_not_stats! {
    pub(crate) mod stats;
}

cfg_rt! {
    mod basic_scheduler;
    use basic_scheduler::BasicScheduler;

    mod blocking;
    use blocking::BlockingPool;
    pub(crate) use blocking::spawn_blocking;

    mod builder;
    pub use self::builder::Builder;

    pub(crate) mod context;
    pub(crate) mod driver;

    use self::enter::enter;

    mod handle;
    pub use handle::{EnterGuard, Handle, TryCurrentError};

    mod spawner;
    use self::spawner::Spawner;
}

cfg_rt_multi_thread! {
    mod park;
    use park::Parker;
}

cfg_rt_multi_thread! {
    mod queue;

    pub(crate) mod thread_pool;
    use self::thread_pool::ThreadPool;
}

cfg_rt! {
    use crate::task::JoinHandle;

    use std::future::Future;
    use std::time::Duration;

                          
       
                                                                        
                                                                
       
                                                                            
                                                                             
                            
       
                                                               
       
                  
       
                                                                            
                                                                      
       
                                          
                                                       
                           
       
                                                                            
                                                                             
                           
       
                 
       
                                                                              
                                                                               
                                
       
                                                                                 
                                                                                 
                                                
       
                            
                         
                                 
                                   
    #[derive(Debug)]
    pub struct Runtime {
                         
        kind: Kind,

                                                           
        handle: Handle,

                                                         
        blocking_pool: BlockingPool,
    }

                                                                                  
    #[derive(Debug)]
    enum Kind {
                                                    
        CurrentThread(BasicScheduler<driver::Driver>),

                                                  
        #[cfg(feature = "rt-multi-thread")]
        ThreadPool(ThreadPool),
    }

                                                 
    type Callback = std::sync::Arc<dyn Fn() + Send + Sync>;

    impl Runtime {
                                                                             
           
                                                                                           
                        
           
                                                                                    
                                                                                      
                                                                          
           
                                                                   
           
                      
           
                                                                       
           
               
                                        
           
                                   
                          
           
                                 
               
           
                             
                                     
                                                               
                                                         
                                                      
        #[cfg(feature = "rt-multi-thread")]
        #[cfg_attr(docsrs, doc(cfg(feature = "rt-multi-thread")))]
        pub fn new() -> std::io::Result<Runtime> {
            Builder::new_multi_thread().enable_all().build()
        }

                                                      
           
                                                                                            
                                                                    
           
                      
           
               
                                        
           
                                   
                          
           
                                     
           
                                
               
        pub fn handle(&self) -> &Handle {
            &self.handle
        }

                                                   
           
                                                                               
                                                                                   
                               
           
                                                                   
           
                             
           
                      
           
               
                                        
           
                        
                                 
                                             
           
                                              
                            
                                                           
               
               
               
        #[track_caller]
        pub fn spawn<F>(&self, future: F) -> JoinHandle<F::Output>
        where
            F: Future + Send + 'static,
            F::Output: Send + 'static,
        {
            self.handle.spawn(future)
        }

                                                                                       
           
                      
           
               
                                        
           
                        
                                 
                                             
           
                                                         
                                  
                                                           
               
               
        #[track_caller]
        pub fn spawn_blocking<F, R>(&self, func: F) -> JoinHandle<R>
        where
            F: FnOnce() -> R + Send + 'static,
            R: Send + 'static,
        {
            self.handle.spawn_blocking(func)
        }

                                                                         
                                  
           
                                                                                  
                                                                           
                                                                               
           
                                    
           
                                                                           
                                                                                 
           
                                      
           
                                                                   
                                                                            
                                                                       
                                                                               
                                                                              
                                                                             
           
                    
           
                                                                                      
                                           
           
                      
           
                     
                                        
           
                                 
                                              
           
                                                                               
                               
                                  
               
               
           
                                         
        #[track_caller]
        pub fn block_on<F: Future>(&self, future: F) -> F::Output {
            #[cfg(all(tokio_unstable, feature = "tracing"))]
            let future = crate::util::trace::task(future, "block_on", None);

            let _enter = self.enter();

            match &self.kind {
                Kind::CurrentThread(exec) => exec.block_on(future),
                #[cfg(feature = "rt-multi-thread")]
                Kind::ThreadPool(exec) => exec.block_on(future),
            }
        }

                                       
           
                                                                         
                                                                             
                                                                    
           
                                                
                                                       
                                             
           
                     
           
               
                                        
           
                                                  
                                                                      
                                         
                                        
                   
             
           
                       
                                                 
           
                                                   
           
                                                                                   
                                        
                                        
             
               
        pub fn enter(&self) -> EnterGuard<'_> {
            self.handle.enter()
        }

                                                                                  
                             
           
                                                                                   
                                                                                 
                                                                                     
                                                                               
           
                                                                                  
                                                                                  
                                                                                   
                                                                                    
                                                     
           
                      
           
               
                                        
                            
           
                            
                                    
           
                       
                                                     
           
                                            
                                                 
                                                                  
                      
                  
           
                                                                    
             
               
        pub fn shutdown_timeout(mut self, duration: Duration) {
                                                         
            self.handle.clone().shutdown();
            self.blocking_pool.shutdown(Some(duration));
        }

                                                                                      
           
                                                                                         
                                                                                           
                                                                                              
                                                                                             
           
                                                                                              
                                                                                                  
                   
           
                                                                                             
           
               
                                        
           
                       
                                                     
           
                                            
                                                               
                         
                                                       
                  
             
               
        pub fn shutdown_background(self) {
            self.shutdown_timeout(Duration::from_nanos(0))
        }
    }

    #[allow(clippy::single_match)]                                                                   
    impl Drop for Runtime {
        fn drop(&mut self) {
            match &mut self.kind {
                Kind::CurrentThread(basic) => {
                                                                                                  
                                         
                    match self::context::try_enter(self.handle.clone()) {
                        Some(guard) => basic.set_context_guard(guard),
                        None => {
                                                                                   
                              
                                                                                                 
                                                                                 
                        },
                    }
                },
                #[cfg(feature = "rt-multi-thread")]
                Kind::ThreadPool(_) => {
                                                                                             
                                                        
                },
            }
        }
    }
}
