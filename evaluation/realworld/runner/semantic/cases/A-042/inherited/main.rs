#![forbid(unsafe_code)]
use lz4_flex::block::{compress,decompress};
fn main() {
for s in [b"alpha".as_slice(),b"cedar1:cedar2:cedar3"]{let bytes=compress(s);let mut out=[0u8;64];let len=lz4_flex::block::decompress_into(&bytes,&mut out).unwrap();assert_eq!(&out[..len],s);assert_eq!(out.len(),64);}
println!("checked");
}
