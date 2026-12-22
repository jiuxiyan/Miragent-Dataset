#![forbid(unsafe_code)]
use aligned_box::AlignedBox;
fn main() {
let r=std::rc::Rc::new(String::from("ready"));{let y=AlignedBox::new(64,r.clone()).unwrap();assert_eq!(y.as_str(),"ready");assert_eq!(std::rc::Rc::strong_count(&r),2);}assert_eq!(std::rc::Rc::strong_count(&r),1);
println!("checked");
}
