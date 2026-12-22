#![forbid(unsafe_code)]
use rtrb::RingBuffer;
fn main() {
let (mut a,mut b)=RingBuffer::<u32>::new(2);a.push(4).unwrap();a.push(7).unwrap();assert!(a.push(8).is_err());assert_eq!(b.pop().unwrap(),4);a.push(9).unwrap();assert_eq!((b.pop().unwrap(),b.pop().unwrap()),(7,9));
println!("checked");
}
