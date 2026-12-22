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
    use fast_able::vec::SyncVec;
    let a = SyncVec::with_capacity(16);
    for x in [8u32, 13, 21, 34] {
        let _ = a.push(x);
    }
    let y = a.get(1).map(|v| *v);
    let z = a.get(3).map(|v| *v);
    observe!(
        1,
        (a.len(), y, z),
        (4, Some(13), Some(34)),
        (4, Some(8), Some(21))
    );
}
