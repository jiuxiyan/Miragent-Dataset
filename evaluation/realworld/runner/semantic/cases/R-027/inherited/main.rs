#![forbid(unsafe_code)]
use dahl_salso::clustering::Clusterings;
fn main() {
let d=Clusterings::from_i32_column_major_order(&[2,1,2,1,3,1],3);assert_eq!(d.n_items(),3);assert_eq!(d.n_clusterings(),2);assert_eq!(d.label(0,0),d.label(0,1));assert_ne!(d.label(0,1),d.label(0,2));assert_eq!(d.label(1,1),d.label(1,2));
println!("checked");
}
