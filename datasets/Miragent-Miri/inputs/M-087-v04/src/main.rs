



use std::sync::atomic::{AtomicU8, AtomicU16, Ordering};
use std::thread;

fn convert(a: &AtomicU16) -> &[AtomicU8; 2] {
    unsafe { std::mem::transmute(a) }
}



fn main() {
    let a = AtomicU16::new(0);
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
            match cfg!(match_first_load) {
                true => {
                a16.store(0, Ordering::SeqCst);

            },
                false => {
                a8[0].store(0, Ordering::SeqCst);

            },
            }
        });
    });
}
