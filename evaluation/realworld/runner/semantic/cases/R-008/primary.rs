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
    use crossbeam_queue::SegQueue;
    let q = SegQueue::new();
    for i in 10..85 {
        q.push(i);
    }
    let mut out = vec![];
    while let Ok(n) = q.pop() {
        out.push(n)
    }
    observe!(
        1,
        (out, q.is_empty()),
        ((10..85).collect::<Vec<_>>(), true),
        ((10..85).rev().collect::<Vec<_>>(), true)
    );
    let tags = ["plain", "ink", "dawn"];
    let r = SegQueue::new();
    for x in &tags {
        r.push(x);
    }
    let got = (r.pop().ok().copied(), r.pop().ok().copied(), r.len());
    observe!(
        2,
        got,
        (Some("plain"), Some("ink"), 1),
        (Some("plain"), Some("dawn"), 1)
    );
}
