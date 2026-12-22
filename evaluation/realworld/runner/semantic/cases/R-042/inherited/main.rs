#![forbid(unsafe_code)]
use surrealkv::{BytewiseComparator,Comparator};use std::cmp::Ordering;
fn main() {
let c=BytewiseComparator{};let mut words=vec!["stone","sun","star","st"];words.sort_by(|a,b|c.compare(a.as_bytes(),b.as_bytes()));assert_eq!(words,vec!["st","star","stone","sun"]);
println!("checked");
}
