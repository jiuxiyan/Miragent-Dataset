#![forbid(unsafe_code)]
use anyhow::Context;
fn main() {
let e=Err::<(),_>(std::io::Error::new(std::io::ErrorKind::NotFound,"leaf")).context("open").context("batch").unwrap_err();let chain:Vec<_>=e.chain().map(ToString::to_string).collect();assert_eq!(chain,["batch","open","leaf"]);assert_eq!(e.downcast_ref::<std::io::Error>().unwrap().kind(),std::io::ErrorKind::NotFound);
println!("checked");
}
