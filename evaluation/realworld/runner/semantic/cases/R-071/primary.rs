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
    use once_cell::unsync::Lazy;
    use std::cell::Cell;
    let calls = Cell::new(0u32);
    let cell = Lazy::new(|| {
        calls.set(calls.get() + 1);
        String::from("willow")
    });
    let before = calls.get();
    let one = Lazy::force(&cell).clone();
    let two = cell.len();
    observe!(
        1,
        (before, one, two, calls.get()),
        (0, "willow".to_string(), 6, 1),
        (0, "willow".to_string(), 6, 2)
    );
}
