#![forbid(unsafe_code)]
use heapless::Vec;
fn main() {
let mut v=Vec::<u8,3>::new();v.extend_from_slice(&[8,2,5]).unwrap();assert_eq!(v.push(3),Err(3));assert_eq!(v.remove(1),2);v.insert(0,7).unwrap();assert_eq!(v.as_slice(),&[7,8,5]);
println!("checked");
}
