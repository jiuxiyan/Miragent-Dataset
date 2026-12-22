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
    let mut heap = static_alloc::Bump::<[u64; 32]>::uninit();
    let before = heap.level();
    let a = heap.leak_box(106u32).unwrap();
    let b = heap.leak_box(27u64).unwrap();
    let pair = (*a, *b);
    drop(a);
    drop(b);
    let changed = heap.level() != before;
    heap.reset();
    observe!(
        1,
        (pair, changed, heap.level() == before),
        ((106, 27), true, true),
        ((27, 27), true, true)
    );
}
