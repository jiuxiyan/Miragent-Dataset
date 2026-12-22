#![forbid(unsafe_code)]
use transpose::transpose;
fn main() {
let a=[4,6,7,8,2,3,9,1];let mut b=[0;8];let mut c=[0;8];transpose(&a,&mut b,2,4);transpose(&b,&mut c,4,2);assert_eq!(c,a);assert_eq!(b,[4,7,2,9,6,8,3,1]);
println!("checked");
}
