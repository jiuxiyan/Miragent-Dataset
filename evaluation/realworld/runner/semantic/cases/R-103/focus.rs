#![deny(unsafe_code)]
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

use array_queue::ArrayQueue;
fn main() {
    // Unit values make the transition independent of the payload. The primary test also checks typed values.
    let mut a = ArrayQueue::<[(); 8]>::new();
    for _ in 0..4 {
        a.push_back(&()).unwrap();
    }
    let states: Vec<_> = (0..4).map(|_| (a.pop_back().is_some(), a.len())).collect();
    let end = a.pop_back();
    observe!(
        1,
        (states, end),
        (vec![(true, 3), (true, 2), (true, 1), (true, 0)], None),
        (vec![(true, 3), (true, 2), (true, 1), (false, 1)], None)
    );
}
