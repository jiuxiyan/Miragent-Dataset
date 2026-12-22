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
    use nanorand::{Rng, WyRand};
    let mut a = WyRand::new_seed(757);
    let mut b = a.clone();
    let first = a.generate::<u32>();
    let next = a.generate::<u32>();
    let x = b.generate::<u32>();
    let y = b.generate::<u32>();
    observe!(
        1,
        (first == x, next == y, first != next),
        (true, true, true),
        (true, true, false)
    );
    let mut buf = [0u8; 11];
    let mut other = [1u8; 11];
    a.fill(&mut buf[..]);
    b.fill(&mut other[..]);
    observe!(
        2,
        (buf == other, buf[0..3] != buf[7..10]),
        (true, true),
        (false, true)
    );
    let mut c = a.clone();
    let first_c = c.generate::<u64>();
    let second_c = c.generate::<u64>();
    let first_a = a.generate::<u64>();
    observe!(
        3,
        (first_a == first_c, first_a != second_c),
        (true, true),
        (false, false)
    );
}
