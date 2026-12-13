#![forbid(unsafe_code)]
use nanorand::{Rng, WyRand};

#[inline(never)]
fn peek(r: &WyRand) -> usize {
    // Any read of the generator state goes through this shared reference.
    format!("{}", r).len()
}

fn main() {
    // A shared borrow of the thread-local generator ...
    let a = nanorand::tls_rng();
    let rs: &WyRand = &*a;
    // ... outlives a second handle taking a unique borrow of the same object.
    let mut b = nanorand::tls_rng();
    let rb: &mut WyRand = &mut *b;
    rb.reseed(&[4, 5, 6, 7, 8, 9, 10, 11]);
    let n = rb.generate::<u64>();
    // The read is reached through the shared reference taken before the unique one.
    let len = peek(rs);
    println!("n={} stale_read_len={}", n % 2, len);
}
