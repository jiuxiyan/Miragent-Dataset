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
    let sample = b"linden|hollow|".repeat(32);
    let zipped = lzf::compress(&sample).unwrap();
    let restored = lzf::decompress(&zipped, sample.len()).unwrap();
    observe!(
        1,
        (zipped.len() < sample.len(), restored),
        (true, sample.clone()),
        (true, sample[1..].to_vec())
    );
    let block = [5u8, b'm', b'a', b'r', b'i', b'n', b'e'];
    let out = lzf::decompress(&block, 6).unwrap();
    observe!(2, out, b"marine".to_vec(), b"marina".to_vec());
}
