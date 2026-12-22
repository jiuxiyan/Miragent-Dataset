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
    use intaglio::SymbolTable;
    let mut t = SymbolTable::new();
    let a = t.intern("sparrow").unwrap();
    let b = t.intern("ember").unwrap();
    let again = t.intern("sparrow").unwrap();
    observe!(
        1,
        (a == again, b != again, t.len()),
        (true, true, 2),
        (false, true, 3)
    );
    observe!(
        2,
        (t.get(b), t.check_interned("sparrow") == Some(a), t.get(a)),
        (Some("ember"), true, Some("sparrow")),
        (Some("sparrow"), false, Some("ember"))
    );
}
