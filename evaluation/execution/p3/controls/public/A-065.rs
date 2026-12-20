#![forbid(unsafe_code)]
use nanorand::{Rng, WyRand};

fn main() {
    // Full little-endian known-answer vectors for the two seeds.
    let expected_x: [u64; 5] = [
        16292765481176799425,
        15778304849968482104,
        7116806604310374488,
        4534063247754819287,
        13915187322792768016,
    ];
    let expected_y: [u64; 5] = [
        5465023315925113795,
        12654441312904799436,
        17715893968676123169,
        11078359461192077670,
        7182865008873551848,
    ];
    let mut a = WyRand::new_seed(7);
    let mut b = WyRand::new_seed(7);
    let mut c = WyRand::new_seed(11);
    let mut x = [0u64; 5];
    let mut y = [0u64; 5];
    for i in 0..5 {
        x[i] = a.generate();
        y[i] = c.generate();
        assert_eq!(x[i], expected_x[i]);
        assert_eq!(y[i], expected_y[i]);
    }
    for value in x {
        assert_eq!(b.generate::<u64>(), value);
    }
    println!("words=15 seed7={x:?} seed11={y:?}");
}
