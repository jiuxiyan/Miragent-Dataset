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
    let mut v = bytes::BytesMut::from(&b"stone"[..]);
    v.reserve(128);
    v.extend_from_slice(b"river");
    let name = v.split_to(5).freeze();
    observe!(
        1,
        (name.to_vec(), v.to_vec()),
        (b"stone".to_vec(), b"river".to_vec()),
        (b"ston".to_vec(), b"eriver".to_vec())
    );
}
