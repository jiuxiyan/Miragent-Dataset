#![forbid(unsafe_code)]
// Independent Stacked-Borrows UB probe (byte-identical source on both arms; only lzf differs).
// A normal literal LZF frame on an exactly-sized buffer exercises decompress's literal branch.
// Vulnerable 0.3.1 transmutes the shared slice reference `&output[..]` into a raw *mut and writes
// through it via ptr::copy_nonoverlapping (decompress.rs:53), violating Stacked Borrows: Miri rc1
// "tag only grants SharedReadOnly permission" in BOTH profiles. Fixed 0.3.2 replaces the transmute
// with an ordinary checked index assignment / copy_from_slice, so it decompresses cleanly (rc0).
// This is a real defect fixed by 0.3.2, distinct from the advisory's named uninitialized family.
use lzf::decompress;

fn main() {
    let frame = [2u8, b'A', b'B', b'C'];
    let out = decompress(&frame[..], 3).expect("valid literal frame must decompress");
    assert_eq!(&out[..], b"ABC");
    println!("sb_aliasing_decompress: decompressed {:?}", std::str::from_utf8(&out).unwrap());
}
