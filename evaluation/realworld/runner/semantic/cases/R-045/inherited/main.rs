#![forbid(unsafe_code)]
use xxhash_rust::xxh3::{xxh3_64,Xxh3Default};
fn main() {
let row=b"green apple".repeat(8);let mut h=Xxh3Default::new();h.update(&row[..17]);h.update(&row[17..]);assert_eq!(h.digest(),xxh3_64(&row));h.reset();h.update(b"peach");assert_eq!(h.digest(),xxh3_64(b"peach"));
println!("checked");
}
