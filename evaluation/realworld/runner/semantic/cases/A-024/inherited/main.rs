#![forbid(unsafe_code)]
use static_alloc::Bump;
fn main() {
let mut bump=Bump::<[u64;8]>::uninit();let start=bump.level();{let x=bump.leak_box(42u64).unwrap();assert_eq!(*x,42);}let used=bump.level();assert_ne!(start,used);bump.reset();assert_eq!(bump.level(),start);
println!("checked");
}
