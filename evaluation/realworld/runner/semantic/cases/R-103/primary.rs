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
    use array_queue::ArrayQueue;
    let mut q = ArrayQueue::<[u32; 8]>::new();
    let empty = q.pop_back();
    for x in [8, 19, 23, 32] {
        q.push_back(&x).unwrap();
    }
    let tail = q.last().copied();
    let start = q.pop_front();
    observe!(
        1,
        (empty, tail, start, q.len(), q.last().copied()),
        (None, Some(32), Some(8), 3, Some(32)),
        (None, Some(8), Some(8), 3, Some(8))
    );
}
