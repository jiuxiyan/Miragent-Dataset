#![forbid(unsafe_code)]
use array_init_cursor::Cursor;use std::mem::MaybeUninit;
fn main() {
let mut b=[MaybeUninit::<u32>::uninit();5];let (head,tail)=Cursor::new(&mut b).split::<3,2>();head.finish([3,5,7]);tail.finish([9,11]);assert_eq!(std::mem::size_of_val(&b),5*std::mem::size_of::<u32>());
println!("checked");
}
