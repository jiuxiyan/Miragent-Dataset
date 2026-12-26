


use std::sync::atomic::{AtomicUsize, Ordering};
use std::thread::spawn;

#[derive(Copy, Clone)]
struct EvilSend<T>(pub T);

unsafe impl<T> Send for EvilSend<T> {}
unsafe impl<T> Sync for EvilSend<T> {}

fn main() {
    let mut a;
    a = AtomicUsize::new(0);
    let data_ptr = &mut a as *mut AtomicUsize;
    let c = EvilSend(data_ptr);
    unsafe {
        let j1 = spawn(move || {
            let c = c;
            let atomic_ref = &mut *c.0;
            atomic_ref.store(64, Ordering::SeqCst);
        });

        let j2 = spawn(move || {
            let c = c;
            let atomic_ref = &mut *c.0;
            *atomic_ref.get_mut() = 32;
        });

        j1.join().unwrap();
        j2.join().unwrap();
    }
}
