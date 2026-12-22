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
    let mut h = compact_str::CompactString::with_capacity(4);
    h.push_str("haze:");
    h.reserve(95);
    for _ in 0..5 {
        h.push_str("雨/");
    }
    let last = h.pop();
    h.push('山');
    let wanted = format!("haze:{}雨山", "雨/".repeat(4));
    observe!(
        1,
        (h.as_str().to_owned(), last),
        (wanted, Some('/')),
        ("haze:雨".to_owned(), Some('雨'))
    );
}
