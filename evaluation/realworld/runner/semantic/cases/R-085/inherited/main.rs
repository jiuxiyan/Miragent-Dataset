#![forbid(unsafe_code)]
use compact_str::CompactString;
fn main() {
let x="\u{8377}\u{53f6}".repeat(12);let mut s=CompactString::new(&x);let copy=s.clone();assert_eq!(s.pop(),Some('\u{53f6}'));s.push('\u{82b1}');assert_eq!(copy.as_str(),x);assert!(s.as_str().ends_with("\u{8377}\u{82b1}"));assert_eq!(s.len(),x.len());
println!("checked");
}
