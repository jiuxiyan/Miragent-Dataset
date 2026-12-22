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
    use smallbox::{space::S1, SmallBox};
    let mut cell: SmallBox<u32, S1> = SmallBox::new(101);
    *cell += 9;
    let heap: SmallBox<[u16; 12], S1> = SmallBox::new([8; 12]);
    observe!(
        1,
        (*cell, heap[9], heap.is_heap()),
        (110, 8, true),
        (101, 8, true)
    );
}
