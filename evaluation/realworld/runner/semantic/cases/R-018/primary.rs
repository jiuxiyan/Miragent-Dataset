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
    use safe_transmute::{
        guarded_transmute_pod_many_pedantic as restore,
        guarded_transmute_to_bytes_pod_many as bytes,
    };
    let nums = [0x1273u16, 0x8201, 0x57af];
    let stream = bytes(&nums);
    let out = restore::<u16>(stream).unwrap().to_vec();
    observe!(1, out, nums.to_vec(), vec![0x7312, 0x182, 0xaf57]);
    let native: Vec<_> = nums.iter().flat_map(|x| x.to_ne_bytes()).collect();
    let short = native[..4].to_vec();
    observe!(2, stream.to_vec(), native, short);
}
