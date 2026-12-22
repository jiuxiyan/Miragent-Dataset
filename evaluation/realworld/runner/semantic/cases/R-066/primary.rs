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
    let mut m = hashbrown::HashMap::new();
    for n in 0..29 {
        m.insert(n, n * 3);
    }
    for j in (0..29).step_by(2) {
        m.remove(&j);
    }
    m.reserve(90);
    let mut keys = m.keys().copied().collect::<Vec<_>>();
    keys.sort_unstable();
    observe!(
        1,
        (keys, m.get(&2).copied(), m.get(&27).copied()),
        ((1..29).step_by(2).collect::<Vec<_>>(), None, Some(81)),
        ((0..29).step_by(2).collect::<Vec<_>>(), Some(6), None)
    );
}
