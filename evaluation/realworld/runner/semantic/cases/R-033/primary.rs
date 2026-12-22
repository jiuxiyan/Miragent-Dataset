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
    use imageproc::{
        filter::filter_clamped,
        image::{GrayImage, Luma},
        kernel::Kernel,
    };
    let img = GrayImage::from_vec(3, 2, vec![1u8, 2, 6, 3, 9, 17]).unwrap();
    let weights = [0i32, 0, 0, 0, 2, 0, 0, 0, 0];
    let result: GrayImage = filter_clamped::<Luma<u8>, i32, u8>(&img, Kernel::new(&weights, 3, 3));
    observe!(
        1,
        (result.dimensions(), result.into_raw()),
        ((3, 2), vec![2, 4, 12, 6, 18, 34]),
        ((3, 2), vec![1, 2, 6, 3, 9, 17])
    );
}
