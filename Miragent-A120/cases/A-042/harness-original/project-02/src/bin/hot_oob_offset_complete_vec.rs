#[path = "common.rs"]
mod common;
use common::*;

fn main() {
    // Same complete hot-path block, with offset=1 while output position is still zero.
    let mut input = vec![0x0E, 0x01, 0x00, 0xF0, 0x00];
    input.extend(std::iter::repeat(0x5A).take(15));
    let result = lz4_flex::block::decompress(&input, 64);
    show("hot-oob-offset-complete-vec", &result);
}
