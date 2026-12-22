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
    use sized_chunks::Chunk;
    let mut a = Chunk::<String>::new();
    a.push_back("juniper".into());
    a.push_back("cedar".into());
    let mut b = a.clone();
    b.push_front("fir".into());
    let head = a.pop_front();
    observe!(
        1,
        (head, b.pop_front(), b.pop_front(), a.len()),
        (
            "juniper".to_owned(),
            "fir".to_owned(),
            "juniper".to_owned(),
            1
        ),
        ("fir".to_owned(), "fir".to_owned(), "juniper".to_owned(), 2)
    );
}
