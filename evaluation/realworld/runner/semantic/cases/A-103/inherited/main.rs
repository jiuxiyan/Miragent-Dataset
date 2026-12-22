#![forbid(unsafe_code)]
use ringbuf::{traits::*,HeapRb};
fn main() {
let ring=HeapRb::<u32>::new(3);let(mut p,mut c)=ring.split();for n in [1,2,3]{p.try_push(n).unwrap();}assert_eq!(p.try_push(6),Err(6));assert_eq!(c.try_pop(),Some(1));p.try_push(4).unwrap();let mut v=vec![];while let Some(x)=c.try_pop(){v.push(x);}assert_eq!(v,[2,3,4]);
println!("checked");
}
