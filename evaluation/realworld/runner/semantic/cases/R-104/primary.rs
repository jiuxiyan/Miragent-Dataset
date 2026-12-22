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

use autorand::Random;
use std::cell::Cell;
thread_local! {static MADE:Cell<u32>=Cell::new(0);}
struct Ticket;
impl Random for Ticket {
    fn random() -> Self {
        MADE.with(|cell| cell.set(cell.get() + 1));
        Ticket
    }
}
fn main() {
    let a: [Ticket; 4] = Random::random();
    let x = MADE.with(|c| c.get());
    let b: [Ticket; 3] = Random::random();
    observe!(
        1,
        (a.len(), x, b.len(), MADE.with(|c| c.get())),
        (4, 4, 3, 7),
        (4, 3, 3, 6)
    );
}
