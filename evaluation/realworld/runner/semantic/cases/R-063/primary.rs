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
    use byte_struct::ByteStructUnspecifiedByteOrder;
    let v = 0x23658197u32;
    let mut bytes = [0u8; 4];
    v.write_bytes_default_be(&mut bytes);
    observe!(
        1,
        (bytes, u32::read_bytes_default_be(&bytes)),
        (v.to_be_bytes(), v),
        (v.to_le_bytes(), v)
    );
    let u = 0x17296581u32;
    u.write_bytes_default_le(&mut bytes);
    observe!(
        2,
        (bytes, u32::read_bytes_default_le(&bytes)),
        (u.to_le_bytes(), u),
        (u.to_be_bytes(), u)
    );
}
