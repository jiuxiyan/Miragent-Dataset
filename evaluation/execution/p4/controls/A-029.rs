#![forbid(unsafe_code)]
use capnp::{message, serialize, text};

fn main() -> capnp::Result<()> {
    let words = ["morning", "fruit market", "竹林"];
    let mut stream = Vec::new();
    for value in words {
        let mut message = message::Builder::new_default();
        message.set_root::<text::Owned>(value)?;
        let root: text::Reader<'_> = message.get_root_as_reader()?;
        assert_eq!(root.to_str().expect("UTF-8"), value);
        serialize::write_message(&mut stream, &message)?;
    }
    let mut remaining = stream.as_slice();
    for expected in words {
        let before = remaining.len();
        let decoded = serialize::read_message(&mut remaining, message::ReaderOptions::new())?;
        let root: text::Reader<'_> = decoded.get_root()?;
        assert_eq!(root.to_str().expect("UTF-8"), expected);
        assert!(remaining.len() < before);
    }
    assert!(remaining.is_empty());
    println!("roundtrips={}", words.len());
    Ok(())
}
