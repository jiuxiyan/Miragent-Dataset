#![forbid(unsafe_code)]
use bumpalo::Bump;
fn main() {
let mut b=Bump::with_capacity(256);{let mut origin=[2u16,4,6];let a=b.alloc_slice_copy(&origin);origin[0]=8;assert_eq!(a,&[2,4,6]);assert_eq!(origin[0],8);}b.reset();assert_eq!(*b.alloc(15),15);
println!("checked");
}
