//! R-100 · arr 0.6.0 · functional tests of the array that the fix has to keep
//!
//! The three constructors with plain integer elements, indexing and range indexing inside the
//! bounds, a range that is refused, iteration over a reference and `to_slice`. They pass on the
//! original and on the fixed revision alike. The elements own no memory: the original frees the
//! allocation without dropping the elements, which the fix changes, and that is not what these tests
//! are about.
use arr::Array;

#[test]
fn new_zero_and_template_fill_the_array() {
    let a: Array<u32> = Array::new(5);
    let z: Array<u32> = Array::zero(5);
    let t: Array<u32> = Array::new_from_template(5, &7u32);
    for i in 0..5 {
        assert_eq!(a[i], 0);
        assert_eq!(z[i], 0);
        assert_eq!(t[i], 7);
    }
    assert_eq!((a.len(), z.len(), t.len()), (5, 5, 5));
}

#[test]
fn index_mut_changes_the_element() {
    let mut a: Array<u32> = Array::zero(4);
    for i in 0..4 {
        a[i] = i as u32 * 3;
    }
    assert_eq!(a.to_slice(), &[0, 3, 6, 9]);
    a[2] = 100;
    assert_eq!(a.to_slice(), &[0, 3, 100, 9]);
}

#[test]
fn range_indexing_is_checked() {
    let a: Array<u32> = Array::new_from_template(8, &5u32);
    assert_eq!(&a[2..5], &[5, 5, 5]);
    assert_eq!(&a[0..0], &[]);
    assert_eq!(a[0..8].len(), 8);
    let refused = std::panic::catch_unwind(|| {
        let _ = &a[6..9];
    });
    assert!(refused.is_err());
}

#[test]
fn iteration_visits_every_element_in_order() {
    let mut a: Array<u32> = Array::new(4);
    for i in 0..4 {
        a[i] = i as u32 + 1;
    }
    let collected: Vec<u32> = a.iter().copied().collect();
    assert_eq!(collected, [1, 2, 3, 4]);
    let by_loop: Vec<u32> = (&a).into_iter().copied().collect();
    assert_eq!(by_loop, [1, 2, 3, 4]);
    assert_eq!(a.iter().sum::<u32>(), 10);
}

#[test]
fn arrays_of_byte_blocks_keep_their_contents() {
    let block = [1u8, 2, 3, 4];
    let a: Array<[u8; 4]> = Array::new_from_template(3, &block);
    assert_eq!(a[0], block);
    assert_eq!(a[2], [1, 2, 3, 4]);
    let z: Array<[u8; 4]> = Array::zero(2);
    assert_eq!(z[1], [0, 0, 0, 0]);
}
