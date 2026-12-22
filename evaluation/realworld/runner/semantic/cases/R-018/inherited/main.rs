#![forbid(unsafe_code)]
use safe_transmute::guarded_transmute_to_bytes_pod_many as bytes;
fn main() {
let x=[3u32,7,23,121];let left=bytes(&x[..2]);let right=bytes(&x[2..]);assert_eq!([left,right].concat(),bytes(&x));assert_eq!(bytes(&x).len(),16);assert_eq!(x[3],121);
println!("checked");
}
