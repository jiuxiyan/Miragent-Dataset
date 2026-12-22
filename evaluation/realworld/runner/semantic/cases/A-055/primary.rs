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
    use anyhow::Context;
    let x = Err::<(), _>(std::io::Error::new(std::io::ErrorKind::NotFound, "absent"))
        .context("notes")
        .unwrap_err();
    let cause = x.downcast_ref::<std::io::Error>().unwrap().kind();
    let labels = x.chain().map(ToString::to_string).collect::<Vec<_>>();
    observe!(
        1,
        (cause, labels),
        (
            std::io::ErrorKind::NotFound,
            vec!["notes".to_owned(), "absent".to_owned()]
        ),
        (std::io::ErrorKind::NotFound, vec!["notes".to_owned()])
    );
}
