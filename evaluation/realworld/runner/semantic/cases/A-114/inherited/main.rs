#![forbid(unsafe_code)]
use compact_str::CompactString;
fn main() {
let x="荷叶".repeat(12);let mut s=CompactString::new(&x);let copy=s.clone();assert_eq!(s.pop(),Some('叶'));s.push('花');assert_eq!(copy.as_str(),x);assert!(s.as_str().ends_with("荷花"));assert_eq!(s.len(),x.len());
println!("checked");
}
