#![forbid(unsafe_code)]
use fragile::Fragile;
fn main() {
let data=std::rc::Rc::new(12u32);let v=Fragile::new(data.clone());assert!(v.is_valid());assert_eq!(std::rc::Rc::strong_count(&data),2);drop(v);assert_eq!(std::rc::Rc::strong_count(&data),1);
println!("checked");
}
