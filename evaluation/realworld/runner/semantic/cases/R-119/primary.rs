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
    use vm_memory::{VolatileMemory, VolatileSlice};
    let mut data = [0u8; 24];
    let v = VolatileSlice::from(&mut data[..]);
    let items = v.get_array_ref::<u8>(4, 9).unwrap();
    items.store(2, 26);
    items.store(7, 53);
    observe!(
        1,
        (items.load(1), items.load(2), items.load(7), items.load(8)),
        (0, 26, 53, 0),
        (26, 0, 53, 0)
    );
    let single = v.get_ref::<u8>(6).unwrap();
    let before = single.load();
    single.store(91);
    observe!(
        2,
        (before, items.load(2), items.load(7)),
        (26, 91, 53),
        (26, 26, 91)
    );
}
