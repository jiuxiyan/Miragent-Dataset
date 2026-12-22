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
    use simd_json::{to_borrowed_value, to_owned_value, ValueTrait};
    let mut a = br#"{"n":3,"shade":"brick","water":"azure"}"#.to_vec();
    a.extend_from_slice(&[b' '; 96]);
    let mut b = a.clone();
    let x = to_owned_value(&mut a).unwrap();
    let y = to_borrowed_value(&mut b).unwrap();
    let seen = (
        x["shade"].as_string().unwrap(),
        x["water"].as_string().unwrap(),
        y["water"].as_string().unwrap(),
    );
    observe!(
        1,
        seen,
        (
            "brick".to_string(),
            "azure".to_string(),
            "azure".to_string()
        ),
        ("brick".to_string(), "azur".to_string(), "azur".to_string())
    );
}
