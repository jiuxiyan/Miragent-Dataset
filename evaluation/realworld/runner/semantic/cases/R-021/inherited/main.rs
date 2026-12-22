#![forbid(unsafe_code)]
use tokio::io::ReadBuf;
fn main() {
let mut a=[1u8;7];let mut b=ReadBuf::new(&mut a);b.put_slice(&[2,3,4,5]);b.clear();assert!(b.filled().is_empty());b.put_slice(&[8,9]);assert_eq!(b.filled(),&[8,9]);assert_eq!(b.initialized()[2],4);
println!("checked");
}
