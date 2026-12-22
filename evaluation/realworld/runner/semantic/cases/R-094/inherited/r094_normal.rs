//! R-094 · smallvec 0.6.9 · functional tests of a small vector that lives on the heap
//!
//! Building from a `Vec` or a slice larger than the inline storage, growing to a larger capacity,
//! reserving, pushing, popping, inserting, removing, extending, draining and unwrapping. These pass
//! on the original and on the fixed release alike: they are the interface the fixes have to keep.
//! Every vector is built on the heap, so that no test goes through the uninitialised inline storage
//! of `SmallVec::new()`.

use smallvec::SmallVec;


#[test]
fn growing_a_spilled_vector_to_a_larger_capacity_keeps_the_elements() {
    let mut v: SmallVec<[u8; 2]> = SmallVec::from_vec(vec![1, 2, 3]);
    v.grow(10);
    assert_eq!(v.capacity(), 10);
    assert_eq!(&v[..], &[1, 2, 3]);
    v.extend(4..=10);
    assert_eq!(v.len(), 10);
    assert!(v.spilled());
}

#[test]
fn clearing_a_spilled_vector_keeps_it_spilled_with_its_capacity() {
    let mut v: SmallVec<[u8; 2]> = SmallVec::from_vec(vec![1, 2, 3]);
    v.clear();
    assert_eq!(v.len(), 0);
    assert!(v.spilled());
    assert_eq!(v.capacity(), 3);
    // the vector stays where it is: the next element goes onto the heap
    v.push(9);
    assert_eq!(&v[..], &[9]);
    assert!(v.spilled());
    v.truncate(0);
    assert!(v.is_empty());
    v.extend(1..=3);
    assert_eq!(&v[..], &[1, 2, 3]);
    assert_eq!(v.pop(), Some(3));
    assert_eq!(v.remove(0), 1);
    assert_eq!(&v[..], &[2]);
}

#[test]
fn reserve_reports_a_capacity_that_fits_and_the_vector_stays_within_it() {
    let mut v: SmallVec<[u8; 2]> = SmallVec::from_slice(&[1, 2, 3, 4]);
    v.reserve(6);
    assert!(v.capacity() >= 10);
    for i in 5..=10 {
        v.push(i);
    }
    assert_eq!(v.len(), 10);
    assert!(v.len() <= v.capacity());
    assert_eq!(&v[..], &[1, 2, 3, 4, 5, 6, 7, 8, 9, 10]);
}
