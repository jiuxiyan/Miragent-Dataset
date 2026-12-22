#![forbid(unsafe_code)]
use byte_struct::ByteStructUnspecifiedByteOrder;
fn main() {
let mut buf=[0u8;4];0x12345678u32.write_bytes_default_be(&mut buf);assert_eq!(buf,[18,52,86,120]);assert_eq!(u32::read_bytes_default_be(&buf),0x12345678);
println!("checked");
}
