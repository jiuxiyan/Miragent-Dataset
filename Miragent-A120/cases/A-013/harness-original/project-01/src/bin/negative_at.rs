#![forbid(unsafe_code)]
// B224 negative differential harness for the loc-based sibling read_scalar_at.
// Reads a bool at offset 1 where the byte is 2 (not a valid bool discriminant).
// 0.8.4: safe fn -> compiles, Miri invalid-value UB at assume_init.
// 2.0.0: unsafe fn -> E0133 compile rejection under #![forbid(unsafe_code)].
fn main() {
    let bytes = [0u8, 2u8];
    let b: bool = flatbuffers::read_scalar_at::<bool>(&bytes[..], 1);
    if b {
        println!("B224_NEG_AT_TRUE");
    } else {
        println!("B224_NEG_AT_FALSE");
    }
}
