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
    #[cfg(feature = "generic")]
    type Fixed = stackvector::StackVec<i16, 8>;
    #[cfg(not(feature = "generic"))]
    type Fixed = stackvector::StackVec<[i16; 8]>;
    let mut a = Fixed::from_vec(vec![19, -2, 23]);
    a.push(47);
    let b = a.pop();
    observe!(
        1,
        (b, a.as_slice().to_vec()),
        (Some(47), vec![19, -2, 23]),
        (Some(23), vec![19, -2])
    );
}
