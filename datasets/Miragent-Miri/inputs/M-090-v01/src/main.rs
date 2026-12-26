


use std::sync::atomic::{AtomicU8, AtomicU16, Ordering};
use std::thread;

fn convert(a: &AtomicU16) -> &[AtomicU8; 2] {
    unsafe { std::mem::transmute(a) }
}



fn main() {
    let initial_value = 0;
    let a = AtomicU16::new(initial_value);
    let a16 = &a;
    let a8 = convert(a16);

    thread::scope(|s| {
        s.spawn(|| {
            a16.store(1, Ordering::SeqCst);
        });
        s.spawn(|| {
            let idx = if cfg!(fst) { 0 } else { 1 };
            a8[idx].store(1, Ordering::SeqCst);

        });
    });
}
