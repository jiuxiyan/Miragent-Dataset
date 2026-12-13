#![forbid(unsafe_code)]
// B248 r15 bra RUSTSEC-2021-0008 legal control (byte-identical on both arms).
// get/slice over an already-in-memory byte source never reaches fill_buf's
// uninitialized-buffer path, so this compiles and runs cleanly (rc0) under
// default Miri on bra 0.1.0 and 0.1.1; the sliced bytes are asserted.
use bra_probe::Reader;
fn main() {
    let data = [1u8, 2, 3, 4, 5, 6, 7, 8];
    let mut r = Reader::new(&data[..]);
    assert_eq!(r.get(1).unwrap(), 2);
    assert_eq!(r.slice(1..3).unwrap(), &[2, 3]);
    println!("bra legal control clean: {:?}", r.slice(0..4).unwrap());
}
