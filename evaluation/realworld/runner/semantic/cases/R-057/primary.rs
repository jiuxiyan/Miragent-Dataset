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
    let book = spin::RwLock::new(vec![3i32, 7]);
    let before = book.read().clone();
    {
        let mut w = book.write();
        w.push(52);
        w[0] = 6;
    }
    let after = book.try_read().unwrap().clone();
    observe!(
        1,
        (before, after),
        (vec![3, 7], vec![6, 7, 52]),
        (vec![3, 7], vec![3, 7])
    );
}
