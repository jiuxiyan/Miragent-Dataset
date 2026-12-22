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
    use bitvec::prelude::*;
    let mut src = BitVec::<Msb0, u8>::new();
    let input = vec![
        true, false, true, true, false, false, true, false, true, true, false,
    ];
    for x in input.iter() {
        src.push(*x);
    }
    let owned = src.into_boxed_bitslice();
    let out: Vec<_> = (0..owned.len()).map(|i| owned[i]).collect();
    let mut swapped = input.clone();
    swapped.swap(1, 2);
    observe!(1, (out, owned.len()), (input, 11), (swapped, 11));
}
