#![forbid(unsafe_code)]
use eyre::{eyre,WrapErr};
fn main() {
let q:Result<u8,std::io::Error>=Err(std::io::Error::new(std::io::ErrorKind::InvalidInput,"sample"));let e=q.wrap_err("item").unwrap_err();assert_eq!(e.to_string(),"item");assert_eq!(e.root_cause().to_string(),"sample");
println!("checked");
}
