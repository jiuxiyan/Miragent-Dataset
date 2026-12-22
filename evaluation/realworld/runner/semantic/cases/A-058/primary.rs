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
    use crossbeam_epoch::{pin, Atomic};
    use std::sync::atomic::Ordering;
    let a = Atomic::new(55usize);
    let guard = pin();
    let v = a.load(Ordering::SeqCst, &guard);
    let p = format!("{:p}", a);
    let same = format!("{:p}", v);
    observe!(
        1,
        (p.starts_with("0x"), p == same, v.tag()),
        (true, true, 0),
        (true, true, 1)
    );
    let t = v.with_tag(1);
    let rendered = format!("{:p}", t);
    observe!(
        2,
        (
            t.tag(),
            rendered.starts_with("0x"),
            t.as_raw() == v.as_raw()
        ),
        (1, true, true),
        (1, true, false)
    );
    let _cleanup = a;
}
