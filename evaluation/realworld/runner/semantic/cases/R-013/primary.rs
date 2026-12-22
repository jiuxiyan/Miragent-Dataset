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
    let mut m = hashbrown::HashMap::with_capacity(3);
    for k in 0..73 {
        m.insert(k, k * 5 + 2);
    }
    let prev = m.insert(9, 94);
    m.reserve(148);
    observe!(
        1,
        (m.len(), prev, m[&0], m[&9], m[&72]),
        (73, Some(47), 2, 94, 362),
        (73, Some(47), 2, 47, 362)
    );
}
