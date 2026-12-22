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
    use sized_chunks::Chunk;
    let mut a = Chunk::<i16>::new();
    a.push_back(11);
    a.push_back(14);
    a.push_back(18);
    a.insert_from(1, vec![12, 13].into_iter());
    observe!(
        1,
        a.iter().copied().collect::<Vec<_>>(),
        vec![11, 12, 13, 14, 18],
        vec![11, 12, 14, 18]
    );
}
