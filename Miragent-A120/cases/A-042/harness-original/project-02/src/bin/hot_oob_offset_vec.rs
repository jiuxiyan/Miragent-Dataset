#[path = "common.rs"]
mod common;
use common::*;

fn main() {
    // Same hot branch, but little-endian offset = 1 while no output byte exists yet.
    let mut input = vec![0x0E, 0x01, 0x00];
    input.resize(20, 0x70);
    let result = lz4_flex::block::decompress(&input, 256);
    show("hot-oob-offset-vec", &result);
}
