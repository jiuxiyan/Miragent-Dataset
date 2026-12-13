#![forbid(unsafe_code)]
use nanorand::{Rng, WyRand};

fn main() {
    let mut a = nanorand::tls_rng();
    let ra: &mut WyRand = &mut *a;
    // The second handle only needs a read, but `&*b` goes through the same UnsafeCell.
    let b = nanorand::tls_rng();
    let rb: &WyRand = &*b;
    let n = ra.generate::<u64>();
    println!("n={} shared_read={}", n % 2, rb);
}
