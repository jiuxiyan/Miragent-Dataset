//! L-046 · stackvector 1.0.8 · functional tests of a stack vector over an initialised buffer
//!
//! A vector started from a buffer and a length, pushing up to the capacity and refusing the next
//! element, popping, extending from honest iterators and slices, inserting, removing and
//! truncating. These pass on the original and on the fixed release alike: they are the interface
//! the fix has to keep. Every vector is built from an initialised buffer (`from_buf_and_len`), so
//! no test goes through `StackVec::new()`.

use stackvector::StackVec;

fn refuses<F: FnOnce() + std::panic::UnwindSafe>(what: F) {
    assert!(
        std::panic::catch_unwind(what).is_err(),
        "the operation is refused with a panic"
    );
}

#[test]
fn from_buf_and_len_starts_with_the_given_length() {
    let v = StackVec::<[u8; 4]>::from_buf_and_len([9, 8, 7, 6], 2);
    assert_eq!(v.len(), 2);
    assert_eq!(v.capacity(), 4);
    assert_eq!(v.as_slice(), &[9, 8]);
    assert_eq!(v.as_slice().len(), 2);
}

#[test]
fn push_fills_the_vector_to_its_capacity_and_refuses_the_next_element() {
    let mut v = StackVec::<[u8; 4]>::from_buf_and_len([0; 4], 0);
    assert!(v.is_empty());
    for i in 1..=4u8 {
        v.push(i);
    }
    assert_eq!(v.as_slice(), &[1, 2, 3, 4]);
    assert!(std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| v.push(5))).is_err());
    assert_eq!(v.as_slice(), &[1, 2, 3, 4]);
    assert_eq!(v.pop(), Some(4));
    assert_eq!(v.pop(), Some(3));
    assert_eq!(v.as_slice(), &[1, 2]);
    v.push(6);
    assert_eq!(v.as_slice(), &[1, 2, 6]);
}

#[test]
fn extend_from_honest_iterators_and_slices() {
    let mut v = StackVec::<[u8; 8]>::from_buf_and_len([0; 8], 0);
    v.extend(1..=3);
    assert_eq!(v.as_slice(), &[1, 2, 3]);
    v.extend_from_slice(&[4, 5]);
    assert_eq!(v.as_slice(), &[1, 2, 3, 4, 5]);
    v.insert(0, 0);
    v.insert(3, 9);
    assert_eq!(v.as_slice(), &[0, 1, 2, 9, 3, 4, 5]);
    assert_eq!(v.remove(3), 9);
    assert_eq!(v.as_slice(), &[0, 1, 2, 3, 4, 5]);
    v.truncate(2);
    assert_eq!(v.as_slice(), &[0, 1]);
    let mut w = StackVec::<[u8; 4]>::from_buf_and_len([0; 4], 0);
    w.extend((10..13).rev());
    assert_eq!(w.as_slice(), &[12, 11, 10]);
}

#[test]
fn an_iterator_that_fits_is_extended_and_one_that_does_not_fit_is_refused() {
    let mut v = StackVec::<[u8; 4]>::from_buf_and_len([0; 4], 0);
    v.extend(1..=2);
    assert_eq!(v.as_slice(), &[1, 2]);
    // five honest elements do not fit: refused with a panic, whichever side of the fix
    refuses(std::panic::AssertUnwindSafe(|| v.extend(3..8)));
}
