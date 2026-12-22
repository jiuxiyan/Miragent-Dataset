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
    use smallvec::SmallVec;
    let mut a = SmallVec::<[u8; 8]>::new();
    a.push(7);
    a.push(24);
    let inside = !a.spilled();
    a.grow(18);
    a.push(61);
    observe!(
        1,
        (
            inside,
            a.spilled(),
            a.capacity() >= 18,
            a.as_slice().to_vec()
        ),
        (true, true, true, vec![7, 24, 61]),
        (true, false, false, vec![7, 24, 61])
    );
}
