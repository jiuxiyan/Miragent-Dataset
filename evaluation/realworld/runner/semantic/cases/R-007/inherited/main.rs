#![forbid(unsafe_code)]
use compact_str::CompactString;
fn main() {
let mut s=CompactString::new("\u{6c5f}\u{5357}");let copy=s.clone();s.push_str(" garden walk in the afternoon");assert_eq!(copy.as_str(),"\u{6c5f}\u{5357}");assert_eq!(s.pop(),Some('n'));assert!(s.starts_with("\u{6c5f}\u{5357}"));
println!("checked");
}
