#![forbid(unsafe_code)]
use arrow2::array::{Array,PrimitiveArray};
fn main() {
let a=PrimitiveArray::<i32>::from([Some(4),None,Some(6),Some(10)]);assert!(a.is_null(1));assert_eq!(a.null_count(),1);assert_eq!(a.value(3),10);assert_eq!(a.iter().flatten().copied().sum::<i32>(),20);
println!("checked");
}
