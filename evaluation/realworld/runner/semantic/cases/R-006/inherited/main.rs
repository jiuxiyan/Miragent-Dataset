#![forbid(unsafe_code)]
use compact_arena::mk_arena;
fn main() {
mk_arena!(a);let k=a.add(String::from("sky"));let v=a.add(String::from("sea"));a[k].push_str(" blue");assert_eq!(a[k],"sky blue");assert_eq!(a[v],"sea");
println!("checked");
}
