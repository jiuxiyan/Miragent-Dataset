#![forbid(unsafe_code)]
use nanorand::Rng;

fn main() {
    // The mutable capability the crate advertises, used the way its own docs use it:
    // reseed then draw twice, always releasing the borrow between calls.
    let mut rng = nanorand::tls_rng();
    rng.reseed(&[9, 8, 7, 6, 5, 4, 3, 2]);
    let a = rng.generate::<u64>();
    let b = rng.generate::<u64>();
    println!("derived a={} b={} draws=2", a % 2, b % 2);
}

