#![forbid(unsafe_code)]
use std::num::NonZeroUsize;use lru::LruCache;
fn main() {
let mut c=LruCache::new(NonZeroUsize::new(3).unwrap());for (k,v) in [(1,4),(2,5),(3,6)]{c.put(k,v);}assert_eq!(c.peek(&1),Some(&4));assert_eq!(c.pop_lru(),Some((1,4)));assert_eq!(c.pop_lru(),Some((2,5)));assert_eq!(c.len(),1);
println!("checked");
}
