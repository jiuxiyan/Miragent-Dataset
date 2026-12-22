#![forbid(unsafe_code)]
use hashbrown::HashMap;
fn main() {
let mut m=HashMap::new();for k in [4,7,4,9]{*m.entry(k).or_insert(0)+=1;}assert_eq!(m.remove(&4),Some(2));assert_eq!(m.len(),2);assert!(m.contains_key(&9));m.clear();assert!(m.is_empty());
println!("checked");
}
