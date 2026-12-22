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
    use skiplist::{Geometric, SkipList};
    let gen = Geometric::new_with_seed(12, 0.45, 91).unwrap();
    let mut l = SkipList::<i32, 12>::with_level_generator(gen);
    for x in 0..8 {
        l.push_back(x);
    }
    l.clear();
    let n = l.len();
    l.push_back(51);
    l.push_back(66);
    observe!(
        1,
        (n, l.pop_front(), l.pop_back(), l.len()),
        (0, Some(51), Some(66), 0),
        (1, Some(7), Some(66), 1)
    );
}
