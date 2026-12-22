#![forbid(unsafe_code)]
// Evaluator-owned normal client. Controlled substitutions act only on returned data.
fn inspect<T: std::cmp::PartialEq + std::fmt::Debug>(n: u32, got: T, want: T, alternative: T) {
    let inject = std::env::args().nth(1).and_then(|x| x.parse::<u32>().ok()) == Some(n);
    let seen = if inject { alternative } else { got };
    if seen != want {
        eprintln!("mismatch\t{}\t{:?}", n, seen);
        std::process::exit(71);
    }
    println!("ok\t{}\t{:?}", n, seen);
}
macro_rules! observe {
    ($number:expr, $measured:expr, $reference:expr, $contrast:expr $(,)?) => {
        inspect($number, $measured, $reference, $contrast)
    };
}

use rand_core::{
    block::{BlockRng, BlockRngCore},
    RngCore,
};
struct Sequence(u32);
impl BlockRngCore for Sequence {
    type Item = u32;
    type Results = [u32; 4];
    fn generate(&mut self, out: &mut Self::Results) {
        for x in out.iter_mut() {
            *x = self.0;
            self.0 += 1;
        }
    }
}
fn at(n: usize) -> BlockRng<Sequence> {
    let mut r = BlockRng::new(Sequence(21));
    for _ in 0..n {
        r.next_u32();
    }
    r
}
fn bytes(n: usize) -> Vec<u8> {
    let mut v = [0; 12];
    at(n).fill_bytes(&mut v);
    v.to_vec()
}
fn stream(n: u32) -> Vec<u8> {
    (n..n + 3).flat_map(|x| x.to_le_bytes()).collect()
}
fn both(n: u64) -> u64 {
    n | ((n + 1) << 32)
}
fn main() {
    observe!(1, bytes(2), stream(23), stream(22));
    observe!(2, bytes(3), stream(24), stream(25));
    observe!(3, at(2).next_u64(), both(23), both(24));
    observe!(4, at(3).next_u64(), both(24), both(23));
    observe!(5, at(0).next_u64(), both(21), both(22));
    observe!(6, bytes(1), stream(22), stream(21));
}
