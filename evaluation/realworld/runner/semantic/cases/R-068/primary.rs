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
    use http::{HeaderMap, HeaderValue};
    let mut map: HeaderMap<HeaderValue> = HeaderMap::new();
    for v in &["ember", "hazel", "sage"] {
        map.append("x-shade", HeaderValue::from_static(v));
    }
    let drained: Vec<_> = map
        .drain()
        .map(|(k, v)| {
            (
                k.as_str().to_owned(),
                v.map(|x| x.to_str().unwrap().to_owned())
                    .collect::<Vec<_>>(),
            )
        })
        .collect();
    let want = vec![(
        "x-shade".to_string(),
        vec!["ember".to_owned(), "hazel".to_owned(), "sage".to_owned()],
    )];
    let mut alternative = want.clone();
    alternative[0].1.pop();
    observe!(
        1,
        (drained, map.len(), map.is_empty()),
        (want, 0, true),
        (alternative, 0, true)
    );
}
