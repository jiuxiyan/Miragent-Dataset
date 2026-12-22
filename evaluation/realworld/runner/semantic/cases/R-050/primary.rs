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
    use nano_arena::*;
    let mut a = Arena::with_capacity(8);
    let p = a.alloc(27u32);
    let q = a.alloc(10u32);
    let r = a.alloc(4u32);
    *a.get_mut(&q).unwrap() += 5;
    observe!(
        1,
        (a.get(p).copied(), a.get(q).copied(), a.get(r).copied()),
        (Some(27), Some(15), Some(4)),
        (Some(32), Some(10), Some(4))
    );
}
