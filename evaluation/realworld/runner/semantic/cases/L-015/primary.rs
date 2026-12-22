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
    use sized_chunks::InlineArray;
    let mut values = InlineArray::<u16, [u64; 8]>::new();
    for i in 12..18 {
        values.push(i);
    }
    let suffix = values.split_off(2);
    observe!(
        1,
        (
            values.iter().cloned().collect::<Vec<_>>(),
            suffix.iter().cloned().collect::<Vec<_>>()
        ),
        (vec![12, 13], vec![14, 15, 16, 17]),
        (vec![12, 13, 14], vec![15, 16, 17])
    );
}
