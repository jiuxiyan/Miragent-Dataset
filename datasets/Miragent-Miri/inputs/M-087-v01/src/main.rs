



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
            a16.load(Ordering::SeqCst);
        });
        s.spawn(|| {
            a8[0].load(Ordering::SeqCst);
        });
        s.spawn(|| {
            thread::yield_now();
            if cfg!(match_first_load) {
                a16.store(0, Ordering::SeqCst);

            } else {
                a8[0].store(0, Ordering::SeqCst);

            }
        });
    });
}
