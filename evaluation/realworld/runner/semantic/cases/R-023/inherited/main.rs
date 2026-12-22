#![forbid(unsafe_code)]
use bytes::{Bytes,BytesMut};
fn main() {
let mut dst=BytesMut::from(&b"abcde"[..]);let left=dst.split_to(2).freeze();dst.extend_from_slice(b"f");assert_eq!(left.as_ref(),b"ab");assert_eq!(&dst[..],b"cdef");
println!("checked");
}
