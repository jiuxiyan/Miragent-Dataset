


use std::sync::atomic::{AtomicUsize, Ordering};
use std::thread::spawn;

#[derive(Copy, Clone)]
struct EvilSend<T>(pub T);

unsafe impl<T> Send for EvilSend<T> {}
unsafe impl<T> Sync for EvilSend<T> {}

static SYNC: AtomicUsize = AtomicUsize::new(0);

fn main() {
    let mut a = 0u32;
    let b = &mut a as *mut u32;
    let c = EvilSend(b);








    unsafe {
        let j1 = spawn(move || {
            let c = c;
            *c.0 = 1;
            SYNC.store(1, Ordering::Release);
        });

        let j2 = spawn(move || {
            match SYNC.swap(2, Ordering::Relaxed) {
                1 => {

                SYNC.store(3, Ordering::Relaxed);
            },
                _ => {},
            }
        });

        let j3 = spawn(move || {
            let c = c;
            if SYNC.load(Ordering::Acquire) == 3 {
                *c.0
            } else {
                0
            }
        });

        j1.join().unwrap();
        j2.join().unwrap();
        j3.join().unwrap();
    }
}
