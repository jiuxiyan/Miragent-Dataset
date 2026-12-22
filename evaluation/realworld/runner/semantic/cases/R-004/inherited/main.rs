#![forbid(unsafe_code)]
use cdr::{CdrBe,CdrLe,Infinite,serialize,deserialize};
fn main() {
let v=vec![21u16,34,55,89];let a=serialize::<_,_,CdrBe>(&v,Infinite).unwrap();let b=serialize::<_,_,CdrLe>(&v,Infinite).unwrap();assert_ne!(a,b);let x:Vec<u16>=deserialize(&a).unwrap();let y:Vec<u16>=deserialize(&b).unwrap();assert_eq!(x,v);assert_eq!(x,y);
println!("checked");
}
