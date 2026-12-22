#![forbid(unsafe_code)]
use spin::Mutex;
fn main() {
let m=Mutex::new(vec![1,3]);{let mut first=m.lock();assert!(m.try_lock().is_none());first.push(4);}let mut out=m.try_lock().unwrap();assert_eq!(out.pop(),Some(4));assert_eq!(&*out,&[1,3]);
println!("checked");
}
