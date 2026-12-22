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
    use eyre::WrapErr;
    let issue = std::io::Error::new(std::io::ErrorKind::InvalidData, "unexpected row");
    let problem = Err::<(), _>(issue).wrap_err("parse list").unwrap_err();
    let label = problem.to_string();
    let recovered = problem.downcast::<std::io::Error>().unwrap();
    observe!(
        1,
        (label, recovered.kind(), recovered.to_string()),
        (
            "parse list".to_owned(),
            std::io::ErrorKind::InvalidData,
            "unexpected row".to_owned()
        ),
        (
            "parse list".to_owned(),
            std::io::ErrorKind::Other,
            "parse list".to_owned()
        )
    );
}
