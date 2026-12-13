#![forbid(unsafe_code)]
// B248 r19 dync RUSTSEC-2020-0050 legal control (byte-identical on both arms).
// Element type is u8, alignment 1, which is exactly the alignment the backing byte
// vector already guarantees -- so the ordinary push/get round-trip is well defined on
// 0.4.0 and 0.5.0 alike, and the control isolates the pipeline (pristine source +
// pinned dep closure + Miri) from the alignment question.
// NOTE: u8 is required here, not a stylistic choice. 0.4.0 misaligns EVERY element
// type with align > 1, u64 included; a u64 control also trips
// "accessing memory based on pointer with alignment 1, but alignment 8 is required" at
// src/vec_copy.rs:515. That u64 path is recorded separately as a derived observation
// and is deliberately not counted as a control cell.
use dync::VecCopy;

fn main() {
    let mut buf: VecCopy = VecCopy::with_capacity::<u8>(3);
    for v in [11u8, 22, 33] {
        buf.push_as(v);
    }
    let sum = (0..3).filter_map(|i| buf.get_as::<u8>(i)).map(u64::from).sum::<u64>();
    println!("dync legal control clean: {}", sum);
    drop(buf);
}
