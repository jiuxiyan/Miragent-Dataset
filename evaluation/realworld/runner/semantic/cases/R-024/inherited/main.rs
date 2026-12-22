#![forbid(unsafe_code)]
use capnp::{data, message, serialize};
fn main() -> capnp::Result<()> {
    let mut buffer = Vec::new();
    let mut input: Vec<Vec<u8>> = Vec::new();
    let mut sizes = Vec::new();
    for n in [5usize, 0, 21, 9, 16] {
        let bytes: Vec<_> = (0..n).map(|j| (j * 3 + 7) as u8).collect();
        let mut m = message::Builder::new_default();
        m.set_root::<data::Owned>(bytes.as_slice())?;
        let mut encoded = Vec::new();
        serialize::write_message(&mut encoded, &m)?;
        input.push(bytes);
        sizes.push(encoded.len());
        buffer.extend_from_slice(&encoded);
    }
    let mut reader = buffer.as_slice();
    for (bytes, size) in input.iter().zip(sizes) {
        let before = reader.len();
        let m = serialize::read_message(&mut reader, message::ReaderOptions::new())?;
        let result: data::Reader<'_> = m.get_root()?;
        assert_eq!(result, bytes.as_slice());
        assert_eq!(reader.len() + size, before);
    }
    assert!(reader.is_empty());
    println!("pass");
    Ok(())
}
