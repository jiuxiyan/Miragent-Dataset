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

use flumedb::{go_offset_log, read_next, read_prev};
fn frame(text: &str, seq: u8) -> Vec<u8> {
    let mut v = vec![1, 0x86, 0x82, 0x58, 32];
    v.extend_from_slice(&[4u8; 32]);
    v.push(0x67);
    v.extend_from_slice(b"ed25519");
    v.push(0xf6);
    v.extend_from_slice(&[0x82, 0x58, 32]);
    v.extend_from_slice(&[9u8; 32]);
    v.push(0x66);
    v.extend_from_slice(b"sha256");
    v.push(seq);
    v.push(0xfb);
    v.extend_from_slice(&12f64.to_be_bytes());
    let value = format!("{:?}", text);
    v.push(0x40 + value.len() as u8);
    v.extend_from_slice(value.as_bytes());
    let mut out = (v.len() as u64).to_be_bytes().to_vec();
    out.extend(v);
    out
}
fn main() {
    let first = frame("map", 2);
    let second = frame("graph", 3);
    let cut = first.len() as u64;
    let stream = [first, second].concat();
    let total = stream.len() as u64;
    let input = stream.as_slice();
    let head = go_offset_log::read_next(0, &input).unwrap();
    let a = String::from_utf8(head.entry.data).unwrap();
    observe!(
        1,
        (a.contains("\"map\""), head.next),
        (true, cut),
        (true, cut - 8)
    );
    let tail = go_offset_log::read_next(head.next, &input).unwrap();
    let b = String::from_utf8(tail.entry.data).unwrap();
    observe!(
        2,
        (tail.entry.offset, b.contains("\"graph\""), tail.next),
        (cut, true, total),
        (cut, false, total - 1)
    );
    let mut page = vec![];
    page.extend_from_slice(&4u32.to_be_bytes());
    page.extend_from_slice(b"leaf");
    page.extend_from_slice(&4u32.to_be_bytes());
    page.extend_from_slice(&16u32.to_be_bytes());
    let log = page.as_slice();
    let first = read_next::<u32, _>(0, &log).unwrap();
    let last = read_prev::<u32, _>(first.next, &log).unwrap();
    observe!(
        3,
        (first.next, first.entry.data, last.entry.data),
        (16, b"leaf".to_vec(), b"leaf".to_vec()),
        (12, b"leaf".to_vec(), b"lea".to_vec())
    );
}
