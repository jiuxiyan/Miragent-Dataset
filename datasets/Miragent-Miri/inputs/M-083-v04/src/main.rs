


use std::sync::Arc;
use std::sync::atomic::{AtomicUsize, Ordering, fence};
use std::thread;
use std::time::Duration;

fn main() {
    static mut V: u32 = 0;
    fn shared_counter() -> (Arc<AtomicUsize>, Arc<AtomicUsize>) {
        let counter = Arc::new(AtomicUsize::default());
        let peer = counter.clone();
        (counter, peer)
    }
    let (a, b) = shared_counter();
    thread::spawn(move || {
        unsafe { V = 1 }
        b.store(1, Ordering::SeqCst);
    });
    thread::sleep(Duration::from_millis(100));
    fence(Ordering::SeqCst);

    assert_eq!(a.load(Ordering::Relaxed), 1);



    unsafe { V = 2 }
}
