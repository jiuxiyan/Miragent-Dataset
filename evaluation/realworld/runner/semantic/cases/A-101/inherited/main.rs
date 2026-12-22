#![forbid(unsafe_code)]
use ordered_float::{OrderedFloat,NotNan};
fn main() {
let x=NotNan::new(2.5f32).unwrap();let y=NotNan::new(1.25f32).unwrap();assert!(x>y);assert_eq!((x+y).into_inner(),3.75);
println!("checked");
}
