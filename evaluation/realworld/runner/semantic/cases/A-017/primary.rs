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
    use marc::{Field, Tag};
    let f = Field::new(Tag::from(*b"245"), b"10\x1faLake\x1fbwinter");
    let a = f.subfield(b'a');
    let b = f.subfield(b'b');
    let observed = (
        a[0].get_data::<[u8]>().to_vec(),
        b[0].get_data::<[u8]>().to_vec(),
        f.subfields().count(),
    );
    observe!(
        1,
        observed,
        (b"Lake".to_vec(), b"winter".to_vec(), 2),
        (b"Lake".to_vec(), vec![], 1)
    );
}
