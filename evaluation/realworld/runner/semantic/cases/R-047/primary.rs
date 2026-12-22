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
    use arc_swap::{
        access::{Access, Map},
        ArcSwap,
    };
    use std::sync::Arc;
    let state = ArcSwap::from_pointee((8u16, 15u16));
    let view = Map::new(&state, |t: &(u16, u16)| &t.1);
    let saved = view.load();
    state.store(Arc::new((23, 31)));
    let current = view.load();
    observe!(1, (*saved, *current), (15, 31), (15, 15));
}
