#![forbid(unsafe_code)]
use skiplist::SkipList;
fn main() {
let mut q=SkipList::<_,16>::with_level_generator(skiplist::Geometric::new_with_seed(16,0.5,25).unwrap());for v in [2u16,6,8]{q.push_back(v);}q.insert(1,4);assert_eq!(q.pop_back(),Some(8));assert_eq!(q.pop_front(),Some(2));assert_eq!(q.iter().copied().collect::<Vec<_>>(),vec![4,6]);
println!("checked");
}
