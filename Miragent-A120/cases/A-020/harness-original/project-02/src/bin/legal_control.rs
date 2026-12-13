#![forbid(unsafe_code)]
// B248 r13 rgb RUSTSEC-2020-0029 legal control (identical on both arms).
// RGB<u8> components have no padding: u8 satisfies rgb::Pod on the fixed
// 0.8.20 release and ComponentBytes<u8> is always available on 0.8.18, so this
// compiles and runs cleanly (rc0) under default Miri on both versions. The
// assertions pin the functional byte-view contract (3 components -> 3 bytes,
// native-endian values 1/2/3 summed).
use rgb::{ComponentBytes, RGB};

fn main() {
    let px = [RGB::new(1u8, 2u8, 3u8)];
    let bytes = px.as_bytes();
    assert_eq!(bytes.len(), 3);
    assert_eq!(bytes, &[1u8, 2u8, 3u8]);
    let total: u16 = bytes.iter().map(|b| *b as u16).sum();
    assert_eq!(total, 6);
    println!("rgb u8 legal control clean: len=3 sum={}", total);
}
