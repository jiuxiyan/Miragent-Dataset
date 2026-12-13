#[path = "common.rs"]
mod common;
use common::*;

fn main() {
    // token 0x0e: zero literals, match length 4 + 14 = 18; little-endian offset = 0.
    // Twenty bytes force the decoder's hot/safe-distance branch.
    let mut input = vec![0x0E, 0x00, 0x00];
    input.resize(20, 0x70);
    let result = lz4_flex::block::decompress(&input, 256);
    show("hot-zero-offset-vec", &result);
}
