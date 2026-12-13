#![forbid(unsafe_code)]
use spin::RwLock;

fn main() {
    let lock = RwLock::new(0u64);
    for i in 0..50 {
        {
            let mut g = lock.write();
            *g += i;
        }
        {
            let g = lock.read();
            let _ = *g;
        }
    }
    let v = *lock.read();
    println!("B214_LEGAL_CLEAN value={}", v);
}
