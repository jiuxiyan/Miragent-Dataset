


use std::sync::atomic::*;
use std::thread;

fn main() {
    let initial_value = 0;
    let data = AtomicI32::new(initial_value);

    thread::scope(|s| {
        s.spawn(|| unsafe {
            let _val = (&raw const data).read();
            let _val = (&raw const data).cast::<AtomicI8>().as_ref_unchecked().compare_exchange(
                0,
                1,
                Ordering::Relaxed,
                Ordering::Relaxed,
            );
            thread::yield_now();
            unreachable!();
        });
        s.spawn(|| {
            let _val = data.load(Ordering::Relaxed);
        });
    });
}
