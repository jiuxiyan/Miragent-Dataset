#![forbid(unsafe_code)]
use linked_list_allocator::Heap;
fn main() {
let h=Heap::empty();assert_eq!(h.free(),0);assert_eq!(h.used()+h.free(),h.size());
println!("checked");
}
