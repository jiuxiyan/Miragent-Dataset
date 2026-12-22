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
    use std::rc::Rc;
    let unit = Rc::new("mist");
    let mut data = imbl_sized_chunks::Chunk::<Rc<&str>, 8>::new();
    data.push_back(unit.clone());
    data.push_back(unit.clone());
    data.clear();
    let after = Rc::strong_count(&unit);
    data.push_back(Rc::new("dew"));
    let got = *data.pop_front();
    observe!(1, (after, got, data.len()), (1, "dew", 0), (3, "mist", 1));
}
