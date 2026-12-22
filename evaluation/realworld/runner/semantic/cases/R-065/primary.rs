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
    use futures_util::{
        future::{ready, FutureExt},
        stream::{FuturesUnordered, StreamExt},
    };
    let mut fs = FuturesUnordered::new();
    for x in [17u16, 45, 21] {
        fs.push(ready(x));
    }
    let mut out = vec![];
    for _ in 0..3 {
        out.push(fs.next().now_or_never().unwrap().unwrap());
    }
    out.sort_unstable();
    let end = fs.next().now_or_never();
    observe!(
        1,
        (out, end),
        (vec![17, 21, 45], Some(None)),
        (vec![17, 21], Some(Some(45)))
    );
}
