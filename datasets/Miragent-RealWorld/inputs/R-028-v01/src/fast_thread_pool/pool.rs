use crate::stock_pool::StockPool;
use core_affinity::CoreId;
use crossbeam::{atomic::AtomicCell, queue};
use spin::Mutex;
use std::{fmt::Debug, fs, io::Write, sync::Arc, thread};

use super::TaskExecutor;

pub const FILE_CORE_AFFINITY: &str = "./.core_affinity";

pub fn init() {
    _ = fs::remove_file(FILE_CORE_AFFINITY);
    warn!(
        "thread_mod init; remove_file core_affinity: {:?}",
        FILE_CORE_AFFINITY
    );
}

#[cfg(feature = "deal_physical_cpu")]
pub fn get_core_skip() -> usize {
    let core_ids = num_cpus::get();
    let core_physical = num_cpus::get_physical();
    if core_ids / core_physical == 2 {
        warn!("core_ids: {core_ids}, core_physical: {core_physical}; skip 2");
        2
    } else {
        1
    }
}

#[cfg(not(feature = "deal_physical_cpu"))]
pub fn get_core_skip() -> usize {
    1
}

/// Thread pool
/// Manages threads in a pool.
/// The default pool has one thread per four CPU cores and receives tasks by default.
/// An API enables dedicated high-performance mode, with at most one thread per five CPU cores (25 threads on a 128-core CPU).
/// fast_threads assigns a task to the current thread if it had the fewest tasks in the last 10 ms.
/// Uses core_affinity to get the CPU core count.
/// If a thread is already running a task for this stock, use that thread. Once all its tasks finish, use the thread with the fewest tasks.
pub struct ThreadPool {
    pub threads_share: Vec<TaskExecutor>,
    pub threads_fast: crate::vec::SyncVec<TaskExecutor>,

    pub switch_thread_index: Mutex<i32>,

    // pub least_busy_fast_thread: AtomicCell<usize>,
    /// Track which thread is handling the current stock in high-performance mode.
    pub threads_fast_idx: StockPool<AtomicCell<Option<usize>>>,

    /// Track the number of active tasks for the current stock in high-performance mode.
    // fast_task_counts: StockPool<Arc<()>>,

    /// Prevent tasks for the same stock from running concurrently.
    pub stock_lock: StockPool<Arc<spin::Mutex<()>>>,
    // Number of cores
    // core_num: Vec<core_affinity::CoreId>,
    // current_core: AtomicCell<i32>,
}

// pub struct Pto<T: Debug + Default>(AtomicCell<T>);
// impl<T: Debug + Default> Deref for Pto<T> {
//     type Target = AtomicCell<T>;
//     fn deref(&self) -> &Self::Target {
//         &self.0
//     }
// }
// impl<T: Debug + Default + Copy> Debug for Pto<T> {
//     fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
//         f.write_str(&format!("{:?}", self.load()))
//     }
// }
// impl<T: Debug + Default> Default for Pto<T> {
//     fn default() -> Self {
//         Pto(AtomicCell::new(T::default()))
//     }
// }

impl ThreadPool {
    pub fn new(mut cpu_fraction_fast: usize, cpu_fraction_share: usize) -> ThreadPool {
        let cpu_num = core_affinity::get_core_ids()
            .unwrap_or_else(|| vec![])
            .len();

        let skip = get_core_skip();
        let cpu_num = cpu_num / skip;
        let num = cpu_num / cpu_fraction_share;

        let core_num = core_affinity::get_core_ids().unwrap_or_else(|| {
            warn!("\u{83b7}\u{53d6}cpu\u{6838}\u{5fc3}\u{6570}\u{5931}\u{8d25}"); // Could not get the CPU core count.
            vec![]
        });
        let mut current_core: i32 = core_num.len() as i32;
        let max_core = current_core;

        // Read the previous core bindings.
        _ = fs::File::create_new(FILE_CORE_AFFINITY);
        let intermediate_result = fs::read_to_string(FILE_CORE_AFFINITY);
        let old_cpu_num = intermediate_result
            .expect("open core_affinity file read_to_string error");
        println!("old_cpu_num: {}", old_cpu_num);
        if !old_cpu_num.is_empty() {
            let old_cpu_num = old_cpu_num.replace("\n", ",");
            let old_cpu_num = old_cpu_num.split(',').collect::<Vec<_>>();
            if let Some(old_cpu_num) = old_cpu_num.last() {
                if let Ok(old_cpu_num) = old_cpu_num.parse::<i32>() {
                    current_core = old_cpu_num;
                }
            }
        }
        let skip = get_core_skip() as i32;
        let mut bind_cores = vec![];

        debug!("threads_share cpu count: {}", num);
        let mut shared_threads = Vec::with_capacity(num);
        for _ in 0..num {
            current_core -= skip;
            if current_core < 0 {
                current_core = max_core - 1;
            }
            let core = core_num
                .get(current_core as usize)
                .map(|x| x.clone())
                .unwrap_or_else(|| {
                    warn!("\u{83b7}\u{53d6}cpu\u{6838}\u{5fc3}\u{6570}\u{5931}\u{8d25}"); // Could not get the CPU core count.
                    core_affinity::CoreId { id: 0 }
                });
            bind_cores.push(core.id.to_string());
            shared_threads.push(TaskExecutor::new(core));
        }

        match cpu_fraction_fast == 0 {
            true => {
                cpu_fraction_fast = cpu_num;
            },
            false => (),
        }
        let mut num = cpu_num / cpu_fraction_fast;
        if num == 0 {
            num = 1;
        }
        debug!("theads_fraction_fast cpu count: {}", num);
        let fast_threads = crate::vec::SyncVec::with_capacity(num);

        for _ in 0..num {
            current_core -= skip;
            if current_core < 0 {
                current_core = max_core;
            }

            let core = core_num
                .get(current_core as usize)
                .map(|x| x.clone())
                .unwrap_or_else(|| {
                    warn!("\u{83b7}\u{53d6}cpu\u{6838}\u{5fc3}\u{6570}\u{5931}\u{8d25}"); // Could not get the CPU core count.
                    core_affinity::CoreId { id: 0 }
                });
            bind_cores.push(core.id.to_string());

            fast_threads.push(TaskExecutor::new(core));
        }

        debug!("fast_thread_pool_bind_cores: {:?}", bind_cores);
        // fs::write(FILE_CORE_AFFINITY, bind_cores.join(","))
        //     .expect("write core_affinity file write_all error");

        use std::fs::OpenOptions;
        use std::io::Write;

        {
            let mut file = OpenOptions::new()
                .append(true)
                .open(FILE_CORE_AFFINITY)
                .unwrap();
            // let _ = writeln!(file, "aaa");
            if !old_cpu_num.is_empty() {
                let _ = file.write_all("\n".as_bytes());
            }
            let _ = file.write_all(bind_cores.join(",").as_bytes());
            file.flush().expect("ThreadPoolLite flush error");
        }

        // std::env::set_var("fast_thread_pool_bind_cores", bind_cores.join(","));

        let r = ThreadPool {
            threads_share: shared_threads,
            threads_fast: fast_threads,
            // least_busy_fast_thread: 0.into(),
            threads_fast_idx: StockPool::new(),
            // fast_task_counts: StockPool::new(),
            stock_lock: StockPool::new(),
            switch_thread_index: (-1).into(),
            // core_num,
            // current_core: -1.into(),
        };

        // let r1 = r.clone();
        // std::thread::spawn(move || loop {
        //     r1.loop_least_busy_thread();
        //     std::thread::sleep(std::time::Duration::from_millis(10));
        // });
        r
    }

    /// Get the index of the thread with the fewest tasks.
    ///
    /// Scan the fast pool for the thread with the lowest task count.
    /// Return the index immediately if a thread has no tasks,
    /// since that thread is idle. Otherwise, return the index of the thread with the fewest tasks.
    /// Use this index to balance the workload by assigning new tasks to the least busy thread.
    /*
    pub fn count_task_min(&self) -> usize {
        // Start with the task count of the first thread and index zero.
        let mut min_count = self.theads_fast[0].count.load();
        let mut min_index = 0;

        // Iterate over the threads in the fast pool.
        for (i, thread) in self.theads_fast.iter().enumerate() {
            let count = thread.count.load();

            // Return the index of an idle thread immediately.
            if count == 0 {
                min_index = i;
                break;
            }

            // Update the minimum count and index if this thread has fewer tasks.
            if count < min_count {
                min_count = count;
                min_index = i;
            }
        }

        // Return the index of the thread with the fewest tasks.
        min_index
    }
    */

    /// Get the index of the next thread to balance the workload.
    ///
    /// Choose each thread in turn to distribute tasks evenly.
    /// A mutex protects access to the index across threads.
    ///
    /// # Return value
    /// Determine which thread should run the next task based on the current state of the pool.
    /// This balances assignments so that one thread does not get overloaded while others sit idle.
    ///
    /// Use `i7` to calculate a fallback index if the lock is unavailable.
    ///
    /// The `IdxStatus` enum tells the thread whether to keep the calculated index (`Remember`)
    /// or discard it and use another index after losing the race for the lock (`Discard`).
    /// Return the selected thread index.
    pub fn count_task_min(&self, i7: i32) -> IdxStatus {
        // Get the pool size to calculate the next thread index.
        // Get the number of threads in the pool.
        let len = self.threads_fast.len();

        // Try to lock the task assignment index. If the lock is busy, return a fallback index based on `i7`.
        // Lock the index that controls thread selection.
        let mut min_index: spin::MutexGuard<i32> = match self.switch_thread_index.try_lock() {
            Some(mutex) => mutex,
            None => return IdxStatus::Discard(i7 as usize % len),
        };

        // Wrap zero to the highest index. Otherwise, decrement the index to cycle through the threads.
        // This keeps the index in bounds on wraparound.
        if *min_index == 0 || *min_index == -1 {
            *min_index = len as i32 - 1;
        } else {
            *min_index -= 1;
        }

        // Return the saved index and tell the thread to remember it for the next call.
        // Return the saved index.
        let r = *min_index as usize;
        self.threads_fast_idx[i7].store(Some(r));
        IdxStatus::Remember(r)
    }

    #[inline(always)]
    pub fn spawn<F>(&self, i7: i32, f: F)
    where
        F: FnOnce(),
        F: Send + 'static,
    {
        let _lock = self.stock_lock[i7].clone();
        let index = i7 % self.threads_share.len() as i32;
        self.threads_share[index as usize].spawn(move |_core| {
            let _lock = _lock.lock();
            // #[cfg(debug_assertions)]
            // print!("High-performance mode, shared thread ({i7}): {index} ");
            f();
            drop(_lock);
        });
    }

    #[inline(always)]
    pub fn spawn_fast<F>(&self, i7: i32, f: F)
    where
        F: FnOnce(),
        F: Send + 'static,
    {
        let mut on_fast_idx = -1;

        // Find the thread with the fewest tasks.
        #[cfg(not(feature = "thread_dispatch"))]
        let thread_idx = self.threads_fast_idx[i7].load().unwrap_or_else(|| {
            let min = self.count_task_min(i7);
            let idx = min.get_idx();
            if let IdxStatus::Remember(idx) = &min {
                on_fast_idx = *idx as i32;
            }
            idx
        });

        // Use this thread if fewer than five tasks are queued. Otherwise, find the thread with the fewest tasks.
        // When tasks back up, the scheduler submits work to the thread with the fewest tasks.
        #[cfg(feature = "thread_dispatch")]
        let thread_idx = match self.threads_fast_idx[i7].load() {
            Some(i) if self.threads_fast[i].count.load() < 1000 => i,
            _ => {
                let min = self.count_task_min(i7);
                let idx = min.get_idx();
                if let IdxStatus::Remember(idx) = &min {
                    on_fast_idx = *idx as i32;
                }
                idx
            }
        };

        // Submit the task.
        let lock = self.stock_lock[i7].clone();
        self.threads_fast[thread_idx].spawn(move |core| {
            let lock_v = lock.lock();
            // print!(" {i7} theads_fast: {thread_idx} ");
            f();
            drop(lock_v);
            if on_fast_idx != -1 {
                debug!("on_fast thread; i7: {i7}, cpu: {core}");
            }
        });
    }

    #[inline(always)]
    pub fn spawn_is_fast<F>(&self, i7: i32, is_fast: bool, f: F)
    where
        F: FnOnce(),
        F: Send + 'static,
    {
        if is_fast {
            self.spawn_fast(i7, f);
        } else {
            self.spawn(i7, f);
        }
    }
}

pub enum IdxStatus {
    // Remember the index.
    Remember(usize),
    // Discard the index.
    Discard(usize),
}

impl IdxStatus {
    pub fn get_idx(&self) -> usize {
        match self {
            IdxStatus::Remember(idx) => *idx,
            IdxStatus::Discard(idx) => *idx,
        }
    }
}

       
                 
                                           
                       

           
                                     
                                                              

                                                                               
                                                                                       
                                                                                     

                                
                                                
                                            
                                     
                                                              
                                         
                                                         
                                                     
              
                                                                                                                                                               
                  
                          
                                  
                        
                                                        
          
       

          
                         
                                                                            
                                                    
                                      
                                                      
                                                  
                                                 
                                                                  
                                                                
                                                  
                                                           
                                   
                                                       
                                 
                                             
                 
               
         
                                                                  
     
                                                             
 
