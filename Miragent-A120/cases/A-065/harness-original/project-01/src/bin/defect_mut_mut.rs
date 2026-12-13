#![forbid(unsafe_code)]
use nanorand::{Rng, WyRand};

fn main() {
    // Two independent safe handles to the thread-local generator.
    let mut a = nanorand::tls_rng();
    let mut b = nanorand::tls_rng();
    // Each handle hands out a `&mut WyRand` through its DerefMut impl, whose SAFETY note
    // claims the handle is thread-local and therefore unique. Two handles in one scope
    // make that claim false.
    let ra: &mut WyRand = &mut *a;
    let rb: &mut WyRand = &mut *b;
    ra.reseed(&[1, 2, 3, 4, 5, 6, 7, 8]);
    let n = rb.generate::<u64>();
    println!("n={} wrote_first=true", n % 2);
}
