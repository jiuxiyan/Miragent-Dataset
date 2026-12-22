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
    use std::cmp::Ordering::{Equal, Less};
    use surrealkv::{BytewiseComparator, Comparator, InternalKeyRef};
    let mut buf = Vec::from(b"alder".as_ref());
    buf.extend_from_slice(&((14u64 << 8) | 1u64).to_be_bytes());
    let k = InternalKeyRef::from_encoded(&buf);
    let cmp = BytewiseComparator {};
    let x = (
        k.user_key().to_vec(),
        k.seq_num(),
        cmp.compare(k.user_key(), b"cedar"),
        cmp.compare(k.user_key(), b"alder"),
    );
    observe!(
        1,
        x,
        (b"alder".to_vec(), 14, Less, Equal),
        (b"alder".to_vec(), 14, Equal, Equal)
    );
}
