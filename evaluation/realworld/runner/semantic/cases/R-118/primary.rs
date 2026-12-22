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
    use versionize::{VersionMap, Versionize};
    let mut map = VersionMap::new();
    map.new_version();
    let rev = map.latest_version();
    let mut bytes = Vec::new();
    let text = String::from("palm/\u{96e8}");
    let counts = vec![6u32, 19, 23, 0, 87];
    text.serialize(&mut bytes, &map, rev).unwrap();
    counts.serialize(&mut bytes, &map, rev).unwrap();
    let mut reader = bytes.as_slice();
    let field = String::deserialize(&mut reader, &map, rev).unwrap();
    let restored = Vec::<u32>::deserialize(&mut reader, &map, rev).unwrap();
    let wrong = counts[..4].to_vec();
    observe!(
        1,
        (rev, field, restored, reader.len()),
        (2, text.clone(), counts, 0),
        (2, text, wrong, 0)
    );
}
