#![forbid(unsafe_code)]
#[macro_use] extern crate memoffset;
fn main() {
#[repr(C)]struct B{first:u8,second:u32,last:u16}assert_eq!(offset_of!(B,second),std::mem::offset_of!(B,second));assert_eq!(offset_of!(B,last),8);
println!("checked");
}
