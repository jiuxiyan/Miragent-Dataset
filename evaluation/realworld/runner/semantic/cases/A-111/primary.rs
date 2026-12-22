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
    use stack_collections::StackVec;
    let mut s = StackVec::<u16, 8>::new();
    for n in 10..16 {
        s.push(n);
    }
    let mut it = s.into_iter();
    let head = it.next();
    let rest: Vec<_> = it.collect();
    observe!(
        1,
        (head, rest),
        (Some(10), vec![11, 12, 13, 14, 15]),
        (Some(10), vec![11, 12, 13, 14])
    );
}
