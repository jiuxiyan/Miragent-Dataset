// Normal behaviour of arenavec's arena slices that the fix has to keep.
use arenavec::rc::{Arena, Slice, SliceVec};
use arenavec::ArenaBacking;
use std::cell::Cell;
use std::rc::Rc;

const CAPACITY: usize = 64 << 10;

fn arena() -> Arena {
    Arena::init_capacity(ArenaBacking::SystemAllocation, CAPACITY).unwrap()
}

#[derive(Default)]
struct Counted(Rc<Cell<usize>>);

impl Drop for Counted {
    fn drop(&mut self) {
        self.0.set(self.0.get() + 1);
    }
}

#[test]
fn new_slice_holds_len_defaults() {
    let arena = arena();
    let slice: Slice<String> = Slice::new(arena.inner(), 8);
    assert_eq!(slice.len(), 8);
    assert!(slice.iter().all(|s| s.is_empty()));
    assert_eq!(format!("{:?}", slice), r#"["", "", "", "", "", "", "", ""]"#);

    let slice: Slice<Vec<u32>> = Slice::new(arena.inner(), 3);
    assert_eq!(slice.len(), 3);
    assert_eq!(slice[0], Vec::<u32>::new());
    assert!(slice.iter().all(|v| v.is_empty()));
}

#[test]
fn new_slice_drops_every_element_exactly_once() {
    let arena = arena();
    let slice: Slice<Counted> = Slice::new(arena.inner(), 5);
    let counters: Vec<Rc<Cell<usize>>> = slice.iter().map(|c| c.0.clone()).collect();
    assert!(counters.iter().all(|c| c.get() == 0));
    drop(slice);
    assert!(counters.iter().all(|c| c.get() == 1));
}

#[test]
fn empty_slice_is_usable() {
    let arena = arena();
    let slice: Slice<String> = Slice::new(arena.inner(), 0);
    assert_eq!(slice.len(), 0);
    assert_eq!(slice.iter().count(), 0);
    assert_eq!(format!("{:?}", slice), "[]");
    drop(slice);
}

#[test]
fn slice_vec_grow_shrink_and_clear_keep_elements() {
    let arena = arena();
    let mut v: SliceVec<String> = SliceVec::new(arena.inner());
    for i in 0..5 {
        v.push(format!("item_{}", i));
    }
    v.resize(9, "fill".to_string());
    assert_eq!(v.len(), 9);
    assert_eq!(v[8], "fill");
    assert_eq!(v[2], "item_2");
    v.resize_with(12, || "made".to_string());
    assert_eq!(v.len(), 12);
    assert_eq!(v[11], "made");
    assert_eq!(v[5], "fill");
    v.truncate(6);
    assert_eq!(v.len(), 6);
    assert_eq!(v[4], "item_4");
    assert_eq!(v[5], "fill");
    v.resize(3, "x".to_string());
    assert_eq!(v.len(), 3);
    assert_eq!(v[2], "item_2");
    v.clear();
    assert!(v.is_empty());
    v.push("again".to_string());
    assert_eq!(v.len(), 1);
    assert_eq!(v[0], "again");
    assert_eq!(v.pop().as_deref(), Some("again"));
    assert_eq!(v.pop(), None);
}
