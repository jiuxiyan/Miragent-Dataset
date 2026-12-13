#![forbid(unsafe_code)]
use nanorand::{Rng, WyRand};

fn main() {
    // Two owned, separately seeded generators: no sharing, so no aliasing.
    let mut x = WyRand::new_seed(7);
    let mut y = WyRand::new_seed(11);
    let a = x.generate::<u64>();
    let b = y.generate::<u64>();
    println!("seeded a={} b={} instances=2", a % 3, b % 3);
}
