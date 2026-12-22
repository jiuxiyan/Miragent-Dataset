#![forbid(unsafe_code)]
use crossbeam_epoch::Owned;
fn main() {
let rc=std::rc::Rc::new(String::from("one"));let v=Owned::new(rc.clone());assert_eq!(std::rc::Rc::strong_count(&rc),2);drop(v);assert_eq!(std::rc::Rc::strong_count(&rc),1);
println!("checked");
}
