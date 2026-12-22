#![forbid(unsafe_code)]
use marc::{Field,Tag};
fn main() {
let value=b"  \x1faone\x1fbtwo\x1fact";let a=Field::new(Tag::from(*b"650"),value);assert_eq!(a.subfield(b'a').len(),2);assert_eq!(a.subfield(b'b').len(),1);assert!(a.subfield(b'c').is_empty());
println!("checked");
}
