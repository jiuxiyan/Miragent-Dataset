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
    use qwutils::VecExt;
    use std::rc::Rc;
    let pool = Rc::new(72);
    let mut cells = vec![Rc::new(18)];
    cells.grow_to(5, pool.clone());
    let state = (cells.len(), *cells[0], *cells[4], Rc::strong_count(&pool));
    cells.clear();
    observe!(
        1,
        (state, Rc::strong_count(&pool)),
        ((5, 18, 72, 5), 1),
        ((5, 18, 72, 5), 5)
    );
}
