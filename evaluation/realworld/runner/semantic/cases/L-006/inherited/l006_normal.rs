//! L-006 · smallvec 0.6.9 · functional tests of a small vector that lives on the heap
//!
//! Building from a `Vec` or a slice larger than the inline storage, growing to a larger capacity,
//! reserving, pushing, popping, inserting, removing, extending, draining and unwrapping. These pass
//! on the original and on the fixed release alike: they are the interface the fixes have to keep.
//! Every vector is built on the heap, so that no test goes through the uninitialised inline storage
//! of `SmallVec::new()`.

use smallvec::SmallVec;


#[test]
fn from_vec_and_from_slice_keep_a_vec_beyond_the_inline_size_on_the_heap() {
    let v: SmallVec<[u8; 2]> = SmallVec::from_vec(vec![1, 2, 3]);
    assert!(v.spilled());
    assert_eq!(v.capacity(), 3);
    assert_eq!(&v[..], &[1, 2, 3]);
    let v: SmallVec<[u8; 2]> = SmallVec::from_slice(&[4, 5, 6, 7]);
    assert!(v.spilled());
    assert_eq!(&v[..], &[4, 5, 6, 7]);
    assert_eq!(v.into_vec(), vec![4, 5, 6, 7]);
}

#[test]
fn growing_to_a_larger_capacity_keeps_the_elements() {
    let mut v: SmallVec<[u8; 2]> = SmallVec::from_vec(vec![1, 2, 3]);
    v.grow(8);
    assert_eq!(v.capacity(), 8);
    assert_eq!(&v[..], &[1, 2, 3]);
    for i in 4..=8 {
        v.push(i);
    }
    assert_eq!(&v[..], &[1, 2, 3, 4, 5, 6, 7, 8]);
    assert!(v.spilled());
}

#[test]
fn reserve_push_pop_insert_remove_and_extend_on_the_heap() {
    let mut v: SmallVec<[u8; 2]> = SmallVec::from_vec(vec![1, 2, 3]);
    v.reserve(10);
    assert!(v.capacity() >= 13);
    v.push(4);
    assert_eq!(v.pop(), Some(4));
    v.insert(1, 9);
    assert_eq!(&v[..], &[1, 9, 2, 3]);
    assert_eq!(v.remove(1), 9);
    v.extend(4..=6);
    assert_eq!(&v[..], &[1, 2, 3, 4, 5, 6]);
    let drained: Vec<u8> = v.drain().collect();
    assert_eq!(drained, vec![1, 2, 3, 4, 5, 6]);
    assert!(v.is_empty());
    v.extend(7..=9);
    assert_eq!(v.into_vec(), vec![7, 8, 9]);
}
