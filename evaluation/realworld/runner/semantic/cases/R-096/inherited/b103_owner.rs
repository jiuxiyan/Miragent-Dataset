#![forbid(unsafe_code)]
extern crate linked_hash_map;
use linked_hash_map::LinkedHashMap;
use std::cell::Cell;
use std::rc::Rc;
use std::hash::{BuildHasher, Hasher};
use std::collections::hash_map::DefaultHasher;
struct OwnedHasher(Rc<Cell<u32>>);
impl BuildHasher for OwnedHasher {
    type Hasher = DefaultHasher;
    fn build_hasher(&self) -> DefaultHasher { DefaultHasher::new() }
}
impl Drop for OwnedHasher {
    fn drop(&mut self) { self.0.set(self.0.get() + 1); }
}
#[test]
fn b103_owned_hash_state_dropped_exactly_once() {
    let drops = Rc::new(Cell::new(0));
    let map: LinkedHashMap<u64, u64, OwnedHasher> = LinkedHashMap::with_hasher(OwnedHasher(drops.clone()));
    assert_eq!(drops.get(), 0);
    let mut iter = map.into_iter();
    assert_eq!(drops.get(), 1, "B103_HASH_STATE_NOT_DROPPED_ON_TRANSFER");
    assert_eq!(iter.len(), 0);
    assert_eq!(iter.size_hint(), (0, Some(0)));
    assert_eq!(iter.next(), None);
    assert_eq!(iter.next_back(), None);
    let clone = iter.clone();
    drop(clone);
    drop(iter);
    assert_eq!(drops.get(), 1, "B103_HASH_STATE_NOT_EXACTLY_ONCE");
    assert_eq!(Rc::strong_count(&drops), 1);
    eprintln!("B103_HASH_STATE_EXACTLY_ONCE_PASS drops=1 strong_count=1");
}
