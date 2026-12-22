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
    use rkyv::util::InlineVec;
    let mut a = InlineVec::<u32, 6>::new();
    a.push(3);
    a.push(4);
    a.clear();
    let n = a.len();
    a.push(9);
    observe!(
        1,
        (n, a.as_slice().to_vec()),
        (0, vec![9]),
        (2, vec![3, 4, 9])
    );
}
