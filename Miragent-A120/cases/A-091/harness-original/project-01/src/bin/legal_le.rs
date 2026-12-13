#![forbid(unsafe_code)]
// B204 legal semantic control: scalar u16 LE round-trip through the public
// ByteStructUnspecifiedByteOrder trait. This path never enters the array
// reader (byte_struct_array! macro) and therefore never touches the
// mem::uninitialized root under test. Clean rc0 is required on both endpoints.
use byte_struct::ByteStructUnspecifiedByteOrder;

fn main() {
    let v = u16::read_bytes_default_le(&[0x34, 0x12]);
    assert_eq!(v, 0x1234u16);
    let mut out = [0u8; 2];
    v.write_bytes_default_le(&mut out);
    assert_eq!(out, [0x34, 0x12]);
    println!("B204_LEGAL_SCALAR_ROUNDTRIP_OK");
}
