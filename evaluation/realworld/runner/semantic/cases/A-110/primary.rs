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
    use stable_vec::ExternStableVec;
    let mut a = ExternStableVec::<u32>::with_capacity(8);
    for v in 5..9 {
        a.push(v);
    }
    a.clear();
    observe!(
        1,
        (a.num_elements(), a.next_push_index(), a.get(1).copied()),
        (0, 0, None),
        (1, 4, Some(6))
    );
    for v in [15, 20, 35] {
        a.push(v);
    }
    let lost = a.remove(1);
    a.clear();
    observe!(
        2,
        (lost, a.num_elements(), a.get(2).copied()),
        (Some(20), 0, None),
        (Some(20), 1, Some(35))
    );
    let first = a.push(96);
    let second = a.push(97);
    observe!(
        3,
        (first, second, a.get(0).copied(), a.get(1).copied()),
        (0, 1, Some(96), Some(97)),
        (1, 2, None, Some(96))
    );
}
