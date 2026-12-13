#![forbid(unsafe_code)]
// B248 r12 memoffset RUSTSEC-2019-0011 UB arm (identical on both arms).
// span_of! on memoffset 0.4.0 expands to `let root: T = mem::uninitialized();`
// (src/span_of.rs:174), materializing a value whose integer fields must be
// initialized -> Miri interpreter-level UB (rc1, reading uninitialized memory).
// memoffset 0.5.0 routes the same macro through let_base_ptr!, i.e.
// MaybeUninit::uninit().as_ptr() raw-pointer arithmetic, never materializing
// an uninitialized value -> rc0, returning the correct span 4..8.
#[macro_use]
extern crate memoffset;

#[repr(C)]
struct SpanStruct {
    _pad: u8,
    target: u32,
}

fn main() {
    let span = span_of!(SpanStruct, target);
    println!("span_of target={:?}", span);
}
