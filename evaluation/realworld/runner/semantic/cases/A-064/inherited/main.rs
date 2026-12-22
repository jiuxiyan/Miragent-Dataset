#![forbid(unsafe_code)]
use nano_arena::Arena;
fn main() {
let mut a=Arena::with_capacity(5);let keep=a.alloc(3u32);let removed=a.alloc(8u32);a.truncate(1);assert_eq!(a.len(),1);assert_eq!(keep.value(),Some(0));assert_eq!(removed.value(),None);assert_eq!(a.iter().next(),Some(&3));
println!("checked");
}
