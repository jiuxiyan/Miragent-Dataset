#![forbid(unsafe_code)]
// B248 r13 rgb RUSTSEC-2020-0029 type-confusion arm (identical on both arms).
// Padded is repr(C){u16, u8}: each value occupies 4 bytes with one uninitialized
// padding byte after `b`. On rgb 0.8.18 the safe ComponentBytes::as_bytes()
// reinterprets the whole allocation (padding included) as &[u8]; iterating that
// view reads the uninitialized padding slot, which Miri flags as UB (rc1).
// On rgb 0.8.20 ComponentBytes requires T: rgb::Pod (bytemuck); Padded has
// padding and no Pod impl, so the identical program is rejected at compile
// time (E0599) and the unsound reinterpretation can never be constructed.
use rgb::{ComponentBytes, RGB};

#[derive(Clone, Copy)]
#[repr(C)]
struct Padded {
    a: u16,
    b: u8,
}

fn main() {
    let px = [RGB::new(
        Padded { a: 0x0102, b: 3 },
        Padded { a: 0x0405, b: 6 },
        Padded { a: 0x0708, b: 9 },
    )];
    let bytes = px.as_bytes();
    println!("padded rgb byte view len={}", bytes.len());
    // Observing every byte forces the padding slots to be read.
    let total: u16 = bytes.iter().map(|b| *b as u16).sum();
    println!("padded rgb byte sum={}", total);
}
