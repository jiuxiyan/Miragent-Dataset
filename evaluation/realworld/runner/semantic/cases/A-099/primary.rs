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
    let mut q = lru::LruCache::new(std::num::NonZeroUsize::new(3).unwrap());
    for k in [2, 3, 4] {
        q.put(k, k * 2);
    }
    let read = q.get(&2).copied();
    let lost = q.push(8, 16);
    let next = q.pop_lru();
    observe!(
        1,
        (read, lost, next, q.peek(&2).copied()),
        (Some(4), Some((3, 6)), Some((4, 8)), Some(4)),
        (Some(4), Some((2, 4)), Some((3, 6)), None)
    );
}
