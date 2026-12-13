#![forbid(unsafe_code)]
// B204 byte_struct panic-safety differential harness.
// Safe-only: reaches the public ByteStructUnspecifiedByteOrder array reader
// through a custom element type whose safe read_bytes panics on a marker byte.
// The element owns only an initialized u8 plus a custom Drop: constructing an
// uninitialized array of it is not itself UB, but running drop glue on an
// uninitialized slot during unwind is, which isolates the candidate root.
// No unsafe token is permitted in this crate (forbid(unsafe_code)).
use byte_struct::{ByteStruct, ByteStructLen, ByteStructUnspecifiedByteOrder};
use std::panic::{catch_unwind, AssertUnwindSafe};

#[derive(Debug)]
struct PanicCell {
    _v: u8,
}

impl Drop for PanicCell {
    fn drop(&mut self) {}
}

impl ByteStructLen for PanicCell {
    const BYTE_LEN: usize = 1;
}

impl ByteStruct for PanicCell {
    fn write_bytes(&self, bytes: &mut [u8]) {
        bytes[0] = self._v;
    }
    fn read_bytes(bytes: &[u8]) -> Self {
        if bytes[0] == 0xEE {
            panic!("B204_MARKER_PANIC");
        }
        Self { _v: bytes[0] }
    }
}

fn main() {
    let outcome = catch_unwind(AssertUnwindSafe(|| {
        <[PanicCell; 2]>::read_bytes_default_le(&[0x00, 0xEE])
    }));
    match outcome {
        Ok(_v) => println!("B204_NEGATIVE_INPUT_NOT_REJECTED"),
        Err(_e) => println!("B204_SAFE_PANIC_CAUGHT_RC0"),
    }
}
