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
    use lz4_flex::block::{compress, decompress, decompress_into};
    let original = b"snow-tides ".repeat(40);
    let compressed = compress(&original);
    let restored = decompress(&compressed, original.len()).unwrap();
    observe!(1, restored, original.clone(), original[11..].to_vec());
    let mut buf = [0u8; 10];
    let n = decompress_into(&[0x50, b'a', b'l', b'd', b'e', b'r'], &mut buf).unwrap();
    observe!(2, (n, &buf[..5]), (5, &b"alder"[..]), (4, &b"older"[..]));
}
