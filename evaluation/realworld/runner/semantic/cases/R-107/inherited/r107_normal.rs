// Normal behaviour of arenavec's SliceVec shrink paths that the fix has to keep.
use arenavec::rc::{Arena, SliceVec};
use arenavec::ArenaBacking;
use std::cell::Cell;
use std::rc::Rc;

const CAPACITY: usize = 64 << 10;

fn arena() -> Arena {
    Arena::init_capacity(ArenaBacking::SystemAllocation, CAPACITY).unwrap()
}

#[derive(Clone)]
struct Counted(Rc<Cell<usize>>);

impl Drop for Counted {
    fn drop(&mut self) {
        self.0.set(self.0.get() + 1);
    }
}

#[test]
fn shrink_paths_drop_exactly_the_removed_elements() {
    let arena = arena();
    let count = Rc::new(Cell::new(0));
    let mut v: SliceVec<Counted> = SliceVec::new(arena.inner());
    for _ in 0..5 {
        v.push(Counted(count.clone()));
    }
    v.truncate(2);
    assert_eq!((v.len(), count.get()), (2, 3));
    // resize takes the fill value by value: shrinking drops it unused, and the tail as well
    v.resize(1, Counted(count.clone()));
    assert_eq!((v.len(), count.get()), (1, 5));
    v.resize_with(1, || Counted(count.clone()));
    assert_eq!((v.len(), count.get()), (1, 5));
    v.clear();
    assert_eq!((v.len(), count.get()), (0, 6));
    v.clear();
    assert_eq!(count.get(), 6);
    drop(v);
    assert_eq!(count.get(), 6);
}

#[test]
fn resize_down_then_up_keeps_the_prefix() {
    let arena = arena();
    let mut v: SliceVec<Vec<u8>> = SliceVec::new(arena.inner());
    for i in 0..6 {
        v.push(vec![i as u8; i + 1]);
    }
    v.resize(3, vec![9]);
    assert_eq!(v.len(), 3);
    assert_eq!(v[2], vec![2, 2, 2]);
    v.resize_with(5, Vec::new);
    assert_eq!(v.len(), 5);
    assert_eq!(v[0], vec![0]);
    assert_eq!(v[1], vec![1, 1]);
    assert!(v[3].is_empty());
    assert!(v[4].is_empty());
    v.truncate(5);
    assert_eq!(v.len(), 5);
    v.truncate(0);
    assert!(v.is_empty());
    v.resize_with(2, || vec![4; 4]);
    assert_eq!(v.len(), 2);
    assert_eq!(v[1], vec![4, 4, 4, 4]);
    v.truncate(1);
    assert_eq!(v.len(), 1);
    v.clear();
    assert!(v.is_empty());
}

#[test]
fn growing_past_the_initial_capacity_moves_the_elements() {
    let arena = arena();
    let mut v: SliceVec<String> = SliceVec::with_capacity(arena.inner(), 4);
    for i in 0..40 {
        v.push(format!("e{}", i));
    }
    assert!(v.capacity() >= 40);
    v.truncate(17);
    assert_eq!(v.len(), 17);
    v.resize(33, "z".to_string());
    assert_eq!(v.len(), 33);
    assert_eq!(v[16], "e16");
    assert_eq!(v[17], "z");
    v.resize_with(9, || unreachable!("no element is added when shrinking"));
    assert_eq!(v.len(), 9);
    assert_eq!(v[8], "e8");
}
