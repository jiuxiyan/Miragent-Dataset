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
    use obstack::Obstack;
    let pool = Obstack::with_initial_capacity(32);
    let a = pool.push_copy(37u8);
    let b = pool.push_copy(0x33336666u64);
    let other = pool.copy_from_slice(&[7i16, -4, 23, 11]);
    other[2] += 3;
    *a += 1;
    observe!(
        1,
        (*a, *b, other.to_vec()),
        (38, 0x33336666, vec![7, -4, 26, 11]),
        (37, 0x33336666, vec![7, -4, 26, 11])
    );
}
