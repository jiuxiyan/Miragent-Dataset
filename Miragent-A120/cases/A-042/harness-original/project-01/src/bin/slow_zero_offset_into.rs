#[path = "common.rs"]
mod common;
use common::*;

fn main() {
    // Eleven bytes deliberately miss the hot branch, exercising the generic/slow path.
    let mut input = vec![0x0E, 0x00, 0x00];
    input.resize(11, 0x70);
    let mut output = [0xAA_u8; 32];
    let written = lz4_flex::block::decompress_into(&input, &mut output);
    show_into("slow-zero-offset-into-marker", &output, &written);
}
