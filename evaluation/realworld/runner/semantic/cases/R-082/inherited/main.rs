#![forbid(unsafe_code)]
use stack_collections::StackVec;
fn main() {
let mut x:StackVec<i32,8>=StackVec::new();for n in [4,1,6,3]{x.push(n);}x.retain(|n|*n%2==0);assert_eq!(x.as_slice(),&[4,6]);x.clear();assert!(x.is_empty());
println!("checked");
}
