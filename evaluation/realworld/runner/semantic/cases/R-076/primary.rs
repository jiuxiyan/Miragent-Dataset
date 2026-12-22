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

use rocket_http::uri::{Formatter, Query, UriDisplay};
struct Page;
impl UriDisplay<Query> for Page {
    fn fmt(&self, f: &mut Formatter<Query>) -> std::fmt::Result {
        f.write_named_value("folder", "red green")?;
        f.write_named_value("page", 7u16)
    }
}
fn main() {
    let page: &dyn UriDisplay<Query> = &Page;
    let text = format!("{}", page);
    observe!(
        1,
        text,
        "folder=red%20green&page=7".to_owned(),
        "folder=redgreen&page=7".to_owned()
    );
}
