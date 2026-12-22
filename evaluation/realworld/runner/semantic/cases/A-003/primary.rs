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
    use ash::vk;
    let ready = vk::Result::SUCCESS.result_with_success(37u16).ok();
    let pending = vk::Result::NOT_READY
        .result_with_success(51u16)
        .err()
        .map(|v| v.as_raw());
    let words = [0x07230203u32, 0x00010000, 0, 5, 0];
    let bytes: Vec<u8> = words.iter().flat_map(|w| w.to_le_bytes()).collect();
    let mut src = std::io::Cursor::new(bytes);
    let decoded = ash::util::read_spv(&mut src).unwrap();
    observe!(
        1,
        (ready, pending, decoded),
        (Some(37), Some(1), words.to_vec()),
        (Some(37), None, words.to_vec())
    );
}
