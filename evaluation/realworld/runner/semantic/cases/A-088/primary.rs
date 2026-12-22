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
    use aligned_box::AlignedBox;
    let mut a = AlignedBox::new(32, [7u32, 14, 18]).unwrap();
    let mut b = AlignedBox::new(32, [31u32, 44, 61]).unwrap();
    std::mem::swap(&mut a, &mut b);
    a[0] += 5;
    observe!(
        1,
        (*a, *b),
        ([36, 44, 61], [7, 14, 18]),
        ([36, 44, 61], [31, 44, 61])
    );
}
