#![forbid(unsafe_code)]
use imbl_sized_chunks::Chunk;
fn main() {
let v=std::rc::Rc::new(7);{let mut q=Chunk::<_,8>::new();q.push_back(v.clone());q.push_back(v.clone());assert_eq!(std::rc::Rc::strong_count(&v),3);drop(q.pop_front());assert_eq!(std::rc::Rc::strong_count(&v),2);}assert_eq!(std::rc::Rc::strong_count(&v),1);
println!("checked");
}
