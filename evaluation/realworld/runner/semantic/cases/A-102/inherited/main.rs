#![forbid(unsafe_code)]
use qwutils::VecExt;
fn main() {
let s=std::rc::Rc::new(19);let mut out=vec![];out.grow_to(3,s.clone());assert_eq!(std::rc::Rc::strong_count(&s),4);out.clear();assert_eq!(std::rc::Rc::strong_count(&s),1);
println!("checked");
}
