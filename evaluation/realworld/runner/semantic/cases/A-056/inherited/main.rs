#![forbid(unsafe_code)]
use std::sync::Arc;use arc_swap::ArcSwap;
fn main() {
let v=Arc::new(String::from("one"));let weak=Arc::downgrade(&v);let s=ArcSwap::new(v);let old=s.swap(Arc::new(String::from("two")));assert_eq!(old.as_str(),"one");assert!(weak.upgrade().is_some());drop(old);assert!(weak.upgrade().is_none());assert_eq!(s.load_full().as_str(),"two");
println!("checked");
}
