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

use salsa::Setter;
#[salsa::db]
#[derive(Clone, Default)]
struct Ledger {
    storage: salsa::Storage<Self>,
}
#[salsa::db]
impl salsa::Database for Ledger {}
#[salsa::input]
struct Sample {
    number: i32,
}
#[salsa::tracked]
fn total(db: &dyn salsa::Database, input: Sample) -> i32 {
    input.number(db) + 18
}
fn main() {
    let mut db = Ledger::default();
    let source = Sample::new(&db, 12);
    let before = *total(&db, source);
    let again = *total(&db, source);
    source.set_number(&mut db).to(51);
    let after = *total(&db, source);
    observe!(1, (before, again, after), (30, 30, 69), (30, 30, 30));
}
