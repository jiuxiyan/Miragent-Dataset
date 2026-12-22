#![forbid(unsafe_code)]
use crossbeam_queue::ArrayQueue;
fn main() {
let q=ArrayQueue::new(2);q.push(1).unwrap();q.push(3).unwrap();assert!(q.push(4).is_err());assert_eq!(q.pop().unwrap(),1);q.push(8).unwrap();assert_eq!((q.pop().unwrap(),q.pop().unwrap()),(3,8));assert!(q.is_empty());
println!("checked");
}
