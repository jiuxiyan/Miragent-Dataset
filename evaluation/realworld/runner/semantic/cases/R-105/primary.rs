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
    use postscript::Tape;
    let mut bytes = std::io::Cursor::new(vec![0x19, 0x72, 0x22, 0x33, 0x44, 0x55, 0x06, 0x73]);
    let first: u16 = bytes.take().unwrap();
    let middle: u32 = bytes.take().unwrap();
    let tail: u16 = bytes.take().unwrap();
    observe!(
        1,
        (first, middle, tail, bytes.position()),
        (0x1972, 0x22334455, 0x0673, 8),
        (0x1972, 0x22334455, 0x7306, 8)
    );
}
