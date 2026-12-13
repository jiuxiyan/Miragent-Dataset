#![forbid(unsafe_code)]
use std::sync::Arc;
use std::thread;
use spin::RwLock;

fn main() {
    let lock = Arc::new(RwLock::new(0u64));
    let mut handles = Vec::new();

    for wid in 0u64..2 {
        let l = Arc::clone(&lock);
        handles.push(thread::spawn(move || {
            for i in 0..40 {
                let mut g = l.write();
                *g = *g + 1 + wid * 1000 + i;
            }
        }));
    }
    for _ in 0..2 {
        let l = Arc::clone(&lock);
        handles.push(thread::spawn(move || {
            let mut acc = 0u64;
            for _ in 0..40 {
                let g = l.read();
                acc = acc.wrapping_add(*g);
            }
            let _ = acc;
        }));
    }
    for h in handles {
        let _ = h.join();
    }
    let final_value = *lock.read();
    println!("B214_RACE_DONE value={}", final_value);
}
