#![forbid(unsafe_code)]
// B248 r12 memoffset RUSTSEC-2019-0011 legal control (identical on both arms).
// offset_of! on a plain repr(C) struct is a sound operation on both
// memoffset 0.4.0 and 0.5.0, so both arms must exit rc0 under default Miri
// (empty MIRIFLAGS, Stacked Borrows). The assertions also pin functional
// correctness of the macro under the interpreted target.
#[macro_use]
extern crate memoffset;

#[repr(C)]
struct CtrlStruct {
    first: u32,
    second: u8,
}

fn main() {
    assert_eq!(offset_of!(CtrlStruct, first), 0);
    assert_eq!(offset_of!(CtrlStruct, second), 4);
    println!(
        "legal control clean: first=0 second={}",
        offset_of!(CtrlStruct, second)
    );
}
