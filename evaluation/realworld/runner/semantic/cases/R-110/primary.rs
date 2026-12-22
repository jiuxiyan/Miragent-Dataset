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
    use through::{through, through_and};
    let mut colors = vec![11, 12, 13];
    through(&mut colors, |mut v| {
        v.rotate_left(1);
        v
    });
    observe!(1, colors.clone(), vec![12, 13, 11], vec![11, 12, 13]);
    let removed = through_and(&mut colors, |mut v| {
        let x = v.remove(1);
        (v, x)
    });
    observe!(2, (colors, removed), (vec![12, 11], 13), (vec![12, 13], 11));
}
