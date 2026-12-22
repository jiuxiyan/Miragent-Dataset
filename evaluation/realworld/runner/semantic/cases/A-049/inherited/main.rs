#![forbid(unsafe_code)]
use smallvec::SmallVec;
fn main() {
let mut x=SmallVec::<[i32;2]>::new();for n in [1,3,6,9]{x.push(n);}assert!(x.spilled());assert_eq!(x.remove(1),3);assert_eq!(&x[..],&[1,6,9]);
println!("checked");
}
