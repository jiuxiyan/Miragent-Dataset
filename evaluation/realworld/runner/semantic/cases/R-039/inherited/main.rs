#![forbid(unsafe_code)]
use smallbitvec::SmallBitVec;
fn main() {
let mut z=SmallBitVec::new();for n in 0..90{z.push(n%3==0);}assert_eq!(z.len(),90);assert_eq!(z.iter().filter(|x|*x).count(),30);assert_eq!(z.pop(),Some(false));assert_eq!(z.len(),89);
println!("checked");
}
