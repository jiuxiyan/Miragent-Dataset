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
    let mut buf = [0u8; 12];
    let mut b = tokio::io::ReadBuf::new(&mut buf);
    b.put_slice(b"map");
    b.put_slice(b"le");
    let n = b.remaining();
    let out = b.filled().to_vec();
    b.clear();
    observe!(
        1,
        (out, n, b.remaining()),
        (b"maple".to_vec(), 7, 12),
        (b"map".to_vec(), 9, 12)
    );
}
