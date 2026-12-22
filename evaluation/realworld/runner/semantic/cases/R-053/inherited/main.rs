#![forbid(unsafe_code)]
use rand::{RngCore,SeedableRng,rngs::StdRng};
fn main() {
let mut x=StdRng::seed_from_u64(13);let _=x.next_u64();let mut y=x.clone();let mut a=[0;17];let mut b=[0;17];x.fill_bytes(&mut a);y.fill_bytes(&mut b);assert_eq!(a,b);assert_eq!(x.next_u64(),y.next_u64());assert_ne!(a,[0;17]);
println!("checked");
}
