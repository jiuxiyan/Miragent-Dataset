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
    use fragile::Sticky;
    let s = Sticky::new(vec![27i16, 98, 46]);
    fragile::stack_token!(token);
    let x = s.get(token)[1];
    let ok = s.is_valid();
    let values = s.into_inner();
    observe!(
        1,
        (x, ok, values),
        (98, true, vec![27, 98, 46]),
        (27, true, vec![27, 46])
    );
}
