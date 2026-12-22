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
    use capnp::{message, serialize, text};
    let mut m = message::Builder::new_default();
    m.set_root::<text::Owned>("plaine/sud").unwrap();
    let mut buf = vec![];
    serialize::write_message(&mut buf, &m).unwrap();
    let msg = serialize::read_message(&mut &buf[..], message::ReaderOptions::new()).unwrap();
    let value = msg.get_root::<text::Reader>().unwrap().to_str().unwrap();
    observe!(
        1,
        (value, value.len()),
        ("plaine/sud", 10),
        ("plain/sud", 9)
    );
}
