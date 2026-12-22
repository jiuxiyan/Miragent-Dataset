#![forbid(unsafe_code)]
use rkyv::{to_bytes,from_bytes,rancor::Error};
fn main() {
let v=vec![6u32,1,2,6,7];let b=to_bytes::<Error>(&v).unwrap();let mut d=from_bytes::<Vec<u32>,Error>(&b).unwrap();assert_eq!(v,d);d[0]=10;assert_eq!(v[0],6);
println!("checked");
}
