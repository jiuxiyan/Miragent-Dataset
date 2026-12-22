#![forbid(unsafe_code)]
use dync::VecCopy;
fn main() {
let mut x=[1i32,3,8];let v:VecCopy=VecCopy::from_slice(&x);x[1]=9;assert_eq!(x[1],9);assert_eq!(v.into_vec::<i32>().unwrap(),vec![1,3,8]);
println!("checked");
}
