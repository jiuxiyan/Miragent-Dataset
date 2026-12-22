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

use scratchpad::SliceMoveSource;
fn transfer<S: SliceMoveSource<[u16]>>(s: S) -> Vec<u16> {
    let mut v = Vec::new();
    s.move_elements(|x| v.push(x));
    v
}
fn main() {
    let v: Vec<_> = (13..18).collect();
    observe!(
        1,
        transfer(v),
        vec![13, 14, 15, 16, 17],
        vec![13, 14, 15, 17]
    );
    observe!(
        2,
        transfer([70, 4, 0, 5]),
        vec![70, 4, 0, 5],
        vec![5, 0, 4, 70]
    );
    let mut b = vec![12, 60, 21].into_boxed_slice();
    b[1] = 61;
    observe!(3, transfer(b), vec![12, 61, 21], vec![12, 61]);
}
