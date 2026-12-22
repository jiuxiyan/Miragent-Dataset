#![forbid(unsafe_code)]
use fast_able::vec::SyncVec;
fn main() {
let s=SyncVec::with_capacity(6);let _=s.push(5u32);let first=s.to_vec();let _=s.push(6);assert_eq!(first,vec![5]);assert_eq!(s.to_vec(),vec![5,6]);
println!("checked");
}
