#[path = "common.rs"]
mod common;
use common::*;

fn main() {
    // A complete hot-path block: invalid zero-offset match (18 bytes) followed by a final
    // 15-byte literal sequence. A vulnerable decoder can return Ok instead of rejecting it.
    let mut input = vec![0x0E, 0x00, 0x00, 0xF0, 0x00];
    input.extend(std::iter::repeat(0x5A).take(15));
    let result = lz4_flex::block::decompress(&input, 64);
    show("hot-zero-offset-complete-vec", &result);
}
