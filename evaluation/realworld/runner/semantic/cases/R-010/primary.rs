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
    let (mut writer, mut reader) = direct_ring_buffer::create_ring_buffer::<u32>(8);
    let slots = writer.available();
    assert!(writer.write_element(29));
    assert!(writer.write_element(30));
    let n = reader.available();
    let got = (
        reader.read_element(),
        reader.read_element(),
        reader.read_element(),
    );
    observe!(
        1,
        (n, got, writer.available() == slots),
        (2, (Some(29), Some(30), None), true),
        (2, (Some(30), Some(29), None), true)
    );
}
