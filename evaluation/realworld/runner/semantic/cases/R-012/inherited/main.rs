#![forbid(unsafe_code)]
use generic_array::{GenericArray,typenum::U3};
fn main() {
let mut x=[2i32,5,8];{let s=GenericArray::<i32,U3>::from_mut_slice(&mut x);s[1]+=7;s.reverse();}assert_eq!(x,[8,12,2]);
println!("checked");
}
