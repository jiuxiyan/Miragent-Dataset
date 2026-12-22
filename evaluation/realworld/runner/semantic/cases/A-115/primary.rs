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
    use dync::VecCopy;
    let src = [14u32, 33, 0, 61];
    let a = VecCopy::<()>::from_slice(&src);
    let vals = a.as_slice_as::<u32>().unwrap().to_vec();
    observe!(
        1,
        (vals, a.as_slice_as::<u16>().is_none()),
        (src.to_vec(), true),
        (vec![14, 33, 0], false)
    );
}
