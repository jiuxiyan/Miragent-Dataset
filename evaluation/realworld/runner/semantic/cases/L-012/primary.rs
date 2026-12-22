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
    let mut dict = string_interner::DefaultStringInterner::new();
    let id = dict.get_or_intern("ebb");
    let mut next = dict.clone();
    let copy = next.get_or_intern("ebb");
    let extra = next.get_or_intern("tide");
    let result = (
        id == copy,
        next.resolve(extra),
        dict.resolve(id),
        dict.len(),
        next.len(),
    );
    observe!(
        1,
        result,
        (true, Some("tide"), Some("ebb"), 1, 2),
        (true, Some("tide"), Some("ebb"), 2, 2)
    );
}
