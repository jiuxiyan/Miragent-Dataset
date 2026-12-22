#![forbid(unsafe_code)]
fn main() {
    let plain = "pear orchard ".repeat(20);
    let compact = lzf::compress(plain.as_bytes()).expect("repeating text");
    assert!(!compact.is_empty() && compact.len() < plain.len());
    println!("shorter");
}
