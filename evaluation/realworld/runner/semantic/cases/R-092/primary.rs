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
    use smallvec::SmallVec;
    let mut a = SmallVec::<[i16; 4]>::new();
    for n in -3..7 {
        a.push(n);
    }
    let cap = a.capacity();
    a.grow(cap + 8);
    let view = a.as_slice().to_vec();
    observe!(
        1,
        (view, a.len(), a.capacity() >= cap + 8),
        ((-3..7).collect::<Vec<_>>(), 10, true),
        ((-3..6).collect::<Vec<_>>(), 9, true)
    );
}
