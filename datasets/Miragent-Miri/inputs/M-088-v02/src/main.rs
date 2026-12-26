



use std::sync::atomic::{AtomicU8, AtomicU16, Ordering};
use std::thread;

fn convert(a: &AtomicU16) -> &[AtomicU8; 2] {
    unsafe { std::mem::transmute(a) }
}



fn main() {
    let a = AtomicU16::new(0);
    let a16;
    a16 = &a;
    let a8 = convert(a16);

    thread::scope(|s| {
        s.spawn(|| {
            if cfg!(read_write) {

                thread::yield_now();
            }
            a16.store(1, Ordering::SeqCst);

        });
        s.spawn(|| {
            if cfg!(write_read) {

                thread::yield_now();
            }
            a8[0].load(Ordering::SeqCst);

        });
    });
}
