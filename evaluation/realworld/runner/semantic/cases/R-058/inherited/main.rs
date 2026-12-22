#![forbid(unsafe_code)]
use thread_local::ThreadLocal;use std::cell::Cell;
fn main() {
let mut t=ThreadLocal::<String>::new();assert_eq!(t.get_or(||"lake".to_string()),"lake");assert_eq!(t.get_or(||"other".to_string()),"lake");t.clear();assert!(t.get().is_none());assert_eq!(t.get_or(||"ocean".to_string()),"ocean");
println!("checked");
}
