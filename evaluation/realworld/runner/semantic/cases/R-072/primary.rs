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
    use ordered_float::NotNan;
    let n = |v: f64| NotNan::new(v).unwrap();
    let mut a = n(24.5);
    a -= n(4.0);
    observe!(1, a.into_inner(), 20.5, 24.5);
    let mut b = n(-6.25);
    b += n(3.0);
    observe!(2, b.into_inner(), -3.25, -6.25);
    let mut c = n(1.5);
    c *= n(-4.0);
    observe!(3, c.into_inner(), -6.0, -2.5);
}
