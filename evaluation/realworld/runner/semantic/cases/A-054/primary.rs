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
    use xxhash_rust::xxh3::{xxh3_128, xxh3_64, Xxh3Default};
    let data = b"blueberry|granite|meadow".repeat(22);
    let mut s = Xxh3Default::new();
    for chunk in data.chunks(21) {
        s.update(chunk);
    }
    observe!(1, s.digest(), xxh3_64(&data), xxh3_64(&data[1..]));
    s.reset();
    for chunk in data[..173].chunks(17) {
        s.update(chunk);
    }
    observe!(2, s.digest128(), xxh3_128(&data[..173]), xxh3_128(&data));
}
