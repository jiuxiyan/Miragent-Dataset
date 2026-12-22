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
    use insert_many::InsertMany;
    let mut items = vec!["begin".to_owned(), "finish".to_owned()];
    let more = vec!["red".to_owned(), "blue".to_owned()];
    items.insert_many(1, more.into_iter());
    observe!(
        1,
        items.join("/"),
        "begin/red/blue/finish".to_owned(),
        "begin/finish/red/blue".to_owned()
    );
}
