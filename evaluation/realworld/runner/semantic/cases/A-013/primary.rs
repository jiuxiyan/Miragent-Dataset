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
    let src = [8u8, 21, 34, 55, 89];
    let mut buf = [0u8; 8];
    flatbuffers::emplace_scalar_array(&mut buf, 1, &src);
    observe!(
        1,
        buf,
        [0, 8, 21, 34, 55, 89, 0, 0],
        [0, 8, 21, 34, 89, 0, 0, 0]
    );
    let arr = flatbuffers::Array::<u8, 5>::new(&buf[1..6]);
    observe!(
        2,
        (arr.len(), arr.get(2), arr.get(4)),
        (5, 34, 89),
        (5, 21, 55)
    );
}
