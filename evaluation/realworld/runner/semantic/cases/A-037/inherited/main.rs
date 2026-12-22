#![forbid(unsafe_code)]
use iced_x86::{Register,Mnemonic};
fn main() {
let mut s=std::collections::HashSet::new();for x in [Register::AX,Register::AL,Register::AX]{s.insert(x);}assert_eq!(s.len(),2);assert!(s.contains(&Register::AL));
println!("checked");
}
