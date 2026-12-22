//! R-099 · functional tests of BitVec that pass on the original release and on the fixed release
//! alike: growth with push, reads and writes by index, construction from a slice of bytes in both
//! bit orders, length, truncation and clearing, iteration, clone and equality, with two storage
//! types. Only the public interface, from safe code.
use bitvec::prelude::*;

#[test]
fn bits_pushed_in_order_are_read_back_in_order() {
    let mut bv = BitVec::<Lsb0, u8>::new();
    assert!(bv.is_empty());
    for i in 0..40 {
        bv.push(i % 4 == 0);
    }
    assert_eq!(bv.len(), 40);
    assert!(bv.capacity() >= 40);
    for i in 0..40 {
        assert_eq!(bv[i], i % 4 == 0);
    }
}

#[test]
fn elements_are_written_by_index() {
    let mut bv: BitVec<Msb0, u8> = (0..50).map(|i| i % 2 == 0).collect();
    for i in 0..50 {
        bv.set(i, i % 5 == 0);
    }
    for i in 0..50 {
        assert_eq!(bv[i], i % 5 == 0);
    }
}

#[test]
fn a_slice_of_bytes_is_the_same_bits_in_both_orders() {
    let bytes = [0b1011_0001u8, 0b0100_1110];
    let lsb: BitVec<Lsb0, u8> = BitVec::from_slice(&bytes);
    let msb: BitVec<Msb0, u8> = BitVec::from_slice(&bytes);
    assert_eq!(lsb.len(), 16);
    assert_eq!(msb.len(), 16);
    // the least significant bit of the first byte, then the most significant one
    assert!(lsb[0]);
    assert!(!lsb[1]);
    assert!(lsb[4]);
    assert!(lsb[7]);
    assert!(msb[0]);
    assert!(!msb[1]);
    assert!(msb[2]);
    assert!(!msb[4]);
    let expected: Vec<bool> = (0..16).map(|i| (bytes[i / 8] >> (i % 8)) & 1 == 1).collect();
    let collected: Vec<bool> = lsb.iter().copied().collect();
    assert_eq!(collected, expected);
    let again: BitVec<Lsb0, u8> = lsb.iter().copied().collect();
    assert_eq!(again, lsb);
}

#[test]
fn truncate_and_clear_drop_the_tail() {
    let mut bv: BitVec<Lsb0, u16> = (0..100).map(|i| i % 3 == 0).collect();
    assert_eq!(bv.len(), 100);
    bv.truncate(37);
    assert_eq!(bv.len(), 37);
    for i in 0..37 {
        assert_eq!(bv[i], i % 3 == 0);
    }
    bv.clear();
    assert!(bv.is_empty());
}

#[test]
fn iteration_clone_and_equality() {
    let bv: BitVec<Msb0, u8> = (0..70).map(|i| i % 7 == 0).collect();
    let copy = bv.clone();
    assert_eq!(bv, copy);
    let mut count = 0;
    for (i, bit) in bv.iter().enumerate() {
        assert_eq!(*bit, i % 7 == 0);
        count += 1;
    }
    assert_eq!(count, 70);
    assert_eq!(bv.iter().filter(|bit| **bit).count(), 10);
    assert_eq!(bv.count_ones(), 10);
}
