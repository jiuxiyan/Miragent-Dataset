#![forbid(unsafe_code)]
use slab::Slab;
fn main() {
let mut z=Slab::with_capacity(8);let a=z.insert(3i32);let b=z.insert(5);let c=z.insert(4);let _=z.remove(b);let d=z.insert(13);z[a]+=2;assert_eq!(z[c],4);assert_eq!(z[d],13);assert_eq!(z.iter().map(|(_,x)|*x).sum::<i32>(),22);
println!("checked");
}
