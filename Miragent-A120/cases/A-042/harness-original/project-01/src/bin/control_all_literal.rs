#[path = "common.rs"]
mod common;
use common::*;

fn main() {
    let result = lz4_flex::block::decompress(&[0x30, b'a', b'4', b'9'], 3);
    show("control-all-literal", &result);
    assert_eq!(result.unwrap(), b"a49");
}
