#![forbid(unsafe_code)]
use rgb::{ComponentBytes, RGB};

fn main() {
    let pixels = [RGB::new(1u8, 2, 3), RGB::new(240, 120, 60)];
    let bytes = pixels.as_bytes();
    assert_eq!(bytes.len(), 6);
    assert_eq!(bytes, &[1, 2, 3, 240, 120, 60]);
    assert_eq!(pixels[0..1].as_bytes(), &[1, 2, 3]);
    println!("length={} bytes={bytes:?}", bytes.len());
}
