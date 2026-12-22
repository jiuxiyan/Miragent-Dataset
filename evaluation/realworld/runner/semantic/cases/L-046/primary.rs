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
    let mut a = stackvector::StackVec::<[u16; 8]>::new();
    a.push(15);
    a.extend((3..8).map(|x| x * 2));
    let left = a.capacity() - a.len();
    observe!(
        1,
        (a.as_slice().to_vec(), left),
        (vec![15, 6, 8, 10, 12, 14], 2),
        (vec![15, 6, 8, 10, 12], 3)
    );
}
