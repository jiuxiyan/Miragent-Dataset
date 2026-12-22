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

use ouroboros::self_referencing;
#[self_referencing]
struct Row {
    label: String,
    #[borrows(label)]
    code: &'this str,
}
fn main() {
    let entry = RowBuilder {
        label: "North-C41".to_owned(),
        code_builder: |line| line.split('-').nth(1).unwrap(),
    }
    .build();
    let code = entry.borrow_code().to_string();
    let source = entry.into_heads().label;
    observe!(
        1,
        (code, source),
        ("C41".to_owned(), "North-C41".to_owned()),
        ("North".to_owned(), "North-C41".to_owned())
    );
}
