


use std::sync::atomic::{AtomicI32, Ordering};

fn main() {
    static X: i32 = 0;
    let x = &X as *const i32 as *const AtomicI32;
    let x = unsafe { &*x };
    let (expected_value, new_value) = (1, 2);
    x.compare_exchange(expected_value, new_value, Ordering::Relaxed, Ordering::Relaxed).unwrap_err();
}
