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
    use ringbuf::{traits::*, HeapRb};
    let rb = HeapRb::<u32>::new(7);
    let (mut tx, mut rx) = rb.split();
    for val in [13, 18, 26, 33, 44] {
        tx.try_push(val).unwrap();
    }
    let n = rx.skip(2);
    let first = rx.try_pop();
    observe!(
        1,
        (n, first, rx.occupied_len()),
        (2, Some(26), 2),
        (1, Some(18), 3)
    );
    let removed = rx.clear();
    tx.try_push(95).unwrap();
    observe!(
        2,
        (removed, rx.try_pop(), rx.try_pop()),
        (2, Some(95), None),
        (1, Some(44), Some(95))
    );
}
