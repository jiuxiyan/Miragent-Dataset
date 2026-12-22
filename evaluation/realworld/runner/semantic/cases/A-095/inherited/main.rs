#![forbid(unsafe_code)]
use hashbrown::HashMap;
fn main() {
let mut m=HashMap::new();for n in [1,2,1,3,1]{*m.entry(n).or_insert(0)+=1;}assert_eq!(m.remove(&1),Some(3));assert_eq!(m.values().sum::<i32>(),2);assert_eq!(m.len(),2);
println!("checked");
}
