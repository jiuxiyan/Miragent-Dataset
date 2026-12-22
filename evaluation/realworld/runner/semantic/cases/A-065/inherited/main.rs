#![forbid(unsafe_code)]
use nanorand::{Rng, WyRand};
fn main() {
    assert!(cfg!(target_endian = "little"));
    let mut streams = [
        WyRand::new_seed(41),
        WyRand::new_seed(303),
        WyRand::new_seed(1934),
    ];
    let mut oracles = [41u64, 303, 1934];
    for round in 0..6 {
        for (i, gen) in streams.iter_mut().enumerate() {
            for _ in 0..1 + ((round + 2 * i) % 3) {
                let s = oracles[i].wrapping_add(0xa0761d6478bd642f);
                let mul = u128::from(s) * u128::from(s ^ 0xe7037ed1a0b428db);
                let expected = (mul as u64) ^ ((mul >> 64) as u64);
                oracles[i] = s;
                assert_eq!(gen.generate::<u64>(), expected);
            }
        }
    }
    println!("pass");
}
