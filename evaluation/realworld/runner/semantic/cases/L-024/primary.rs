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
    use arr::Array;
    let base = 17u16;
    let mut fields = Array::new_from_template(5, &base);
    let originals = fields.to_slice().to_vec();
    fields[1] = 25;
    observe!(
        1,
        (originals, fields.to_slice().to_vec(), base),
        (vec![17; 5], vec![17, 25, 17, 17, 17], 17),
        (vec![17; 5], vec![25; 5], 25)
    );
}
