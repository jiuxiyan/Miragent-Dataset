#![forbid(unsafe_code)]
// B224 negative differential harness (entirely safe code).
// Reads an EndianScalar bool from a byte that is not a valid bool discriminant.
// On flatbuffers 0.8.4 read_scalar is a safe fn that assume_init()s arbitrary bytes,
// so this compiles and Miri reports an invalid bool value (UB).
// On flatbuffers 2.0.0 read_scalar is an unsafe fn; under #![forbid(unsafe_code)] this
// safe call is rejected at compile time (E0133), proving the unsound safe surface is gone.
fn main() {
    let bytes = [2u8];
    let b: bool = flatbuffers::read_scalar::<bool>(&bytes[..]);
    if b {
        println!("B224_NEGATIVE_TRUE");
    } else {
        println!("B224_NEGATIVE_FALSE");
    }
}
