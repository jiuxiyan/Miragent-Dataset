#![forbid(unsafe_code)]
use crossbeam_epoch::Owned;
fn main() {
let x=Owned::new(12u64);assert_eq!(x.tag(),0);let y=x.with_tag(1);assert_eq!(y.tag(),1);assert_eq!(*y,12);let z=y.with_tag(0);assert_eq!(*z.into_box(),12);
println!("checked");
}
