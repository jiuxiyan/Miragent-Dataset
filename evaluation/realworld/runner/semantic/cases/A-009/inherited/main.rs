#![forbid(unsafe_code)]
use compact_str::CompactString;
fn main() {
let mut s=CompactString::new("江南");let copy=s.clone();s.push_str(" garden walk in the afternoon");assert_eq!(copy.as_str(),"江南");assert_eq!(s.pop(),Some('n'));assert!(s.starts_with("江南"));
println!("checked");
}
