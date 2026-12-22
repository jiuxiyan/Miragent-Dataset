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
    use rustdx::bytes_helper::{f32_from_le_bytes, u16_from_le_bytes, u32_from_le_bytes};
    let mut bytes = vec![9, 7, 3, 1, 0, 1, 2];
    bytes.extend_from_slice(&3.5f32.to_le_bytes());
    observe!(
        1,
        (
            u16_from_le_bytes(&bytes, 1),
            u32_from_le_bytes(&bytes, 3),
            f32_from_le_bytes(&bytes, 7)
        ),
        (0x0307, 0x02010001, 3.5),
        (0x0703, 0x01000102, 3.5)
    );
}
