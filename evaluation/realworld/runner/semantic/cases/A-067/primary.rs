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

fn main() {
    use rand::{rngs::StdRng, RngCore, SeedableRng};
    let mut a = StdRng::seed_from_u64(2027);
    let mut b = StdRng::seed_from_u64(2027);
    let mut v = [0u8; 16];
    a.fill_bytes(&mut v);
    let mut bytes = vec![];
    for _ in 0..4 {
        bytes.extend_from_slice(&b.next_u32().to_le_bytes())
    }
    let mut short = bytes.clone();
    short.pop();
    observe!(1, v.to_vec(), bytes, short);
    let x = a.next_u32();
    let y = b.next_u32();
    observe!(2, (x == y, x != 0), (true, true), (false, true));
    let lo = b.next_u32() as u64;
    let hi = b.next_u32() as u64;
    observe!(3, a.next_u64(), lo | (hi << 32), hi | (lo << 32));
}
