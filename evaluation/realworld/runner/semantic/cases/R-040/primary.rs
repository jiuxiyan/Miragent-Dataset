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
    let mut a = smallvec::SmallVec::<[u16; 2]>::new();
    for k in [17, 9, 39, 86, 71] {
        a.push(k);
    }
    let removed = a.remove(1);
    observe!(
        1,
        (removed, a.spilled(), a.as_slice().to_vec()),
        (9, true, vec![17, 39, 86, 71]),
        (17, true, vec![9, 39, 86, 71])
    );
}
