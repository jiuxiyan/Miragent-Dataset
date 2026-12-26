


use std::sync::atomic::{AtomicUsize, Ordering};
use std::thread::spawn;

#[derive(Copy, Clone)]
struct EvilSend<T>(pub T);

unsafe impl<T> Send for EvilSend<T> {}
unsafe impl<T> Sync for EvilSend<T> {}

fn main() {
    let initial_value = 0;
    let mut a = AtomicUsize::new(initial_value);
    let b = &mut a as *mut AtomicUsize;
    let c = EvilSend(b);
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
