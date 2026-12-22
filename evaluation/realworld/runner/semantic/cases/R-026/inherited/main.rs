#![forbid(unsafe_code)]
use cryptoki::types::Date;
fn main() {
let empty=Date::new_empty();assert!(empty.is_empty());let a=Date::new(*b"2024",*b"08",*b"21");let b=Date::new(*b"2024",*b"08",*b"22");assert_ne!(a.to_string(),b.to_string());
println!("checked");
}
