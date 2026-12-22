//! R-112 · flumedb 0.1.5 · functional tests of the entry readers over a plain byte slice
//!
//! The two framings the crate reads (a 32-bit and a 64-bit next-offset field), forward and
//! backward reads, and the corrupt-log errors. These pass on the original and on the fixed release
//! alike: entries, offsets and errors are the interface the fix has to keep.

use flumedb::{read_next, read_prev, validate_entry, FlumeOffsetLogError};

fn log_u32() -> Vec<u8> {
    let mut b = vec![0, 0, 0, 8, 1, 2, 3, 4, 5, 6, 7, 8, 0, 0, 0, 8, 0, 0, 0, 20];
    b.extend_from_slice(&[0, 0, 0, 4, 9, 10, 11, 12, 0, 0, 0, 4, 0, 0, 0, 36]);
    b
}

fn log_u64() -> Vec<u8> {
    let mut b = vec![0, 0, 0, 8, 1, 2, 3, 4, 5, 6, 7, 8, 0, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 24];
    b.extend_from_slice(&[0, 0, 0, 4, 9, 10, 11, 12, 0, 0, 0, 4, 0, 0, 0, 0, 0, 0, 0, 44]);
    b
}

#[test]
fn flumedb_slice_forward_and_back_u32() {
    let owned = log_u32();
    let b: &[u8] = &owned;
    let r1 = read_next::<u32, _>(0, &b).expect("entry 0");
    assert_eq!((r1.entry.offset, r1.next), (0, 20));
    assert_eq!(r1.entry.data, [1, 2, 3, 4, 5, 6, 7, 8]);
    let r2 = read_next::<u32, _>(r1.next, &b).expect("entry 1");
    assert_eq!((r2.entry.offset, r2.next), (20, 36));
    assert_eq!(r2.entry.data, [9, 10, 11, 12]);
    let p1 = read_prev::<u32, _>(36, &b).expect("the last entry");
    assert_eq!((p1.entry.offset, p1.next), (20, 36));
    assert_eq!(p1.entry.data, [9, 10, 11, 12]);
    let p2 = read_prev::<u32, _>(p1.entry.offset, &b).expect("the first entry");
    assert_eq!((p2.entry.offset, p2.next), (0, 20));
    assert_eq!(p2.entry.data, [1, 2, 3, 4, 5, 6, 7, 8]);
}

#[test]
fn flumedb_slice_forward_and_back_u64() {
    let owned = log_u64();
    let b: &[u8] = &owned;
    let r1 = read_next::<u64, _>(0, &b).expect("entry 0");
    assert_eq!((r1.entry.offset, r1.next), (0, 24));
    assert_eq!(r1.entry.data, [1, 2, 3, 4, 5, 6, 7, 8]);
    let r2 = read_next::<u64, _>(r1.next, &b).expect("entry 1");
    assert_eq!((r2.entry.offset, r2.next), (24, 44));
    assert_eq!(r2.entry.data, [9, 10, 11, 12]);
    let p = read_prev::<u64, _>(44, &b).expect("the last entry");
    assert_eq!((p.entry.offset, p.next), (24, 44));
    assert_eq!(p.entry.data, [9, 10, 11, 12]);
}

#[test]
fn flumedb_slice_incomplete_and_corrupt_entries() {
    let owned = log_u32();
    let b: &[u8] = &owned;
    // the second entry lost its last bytes
    assert!(read_next::<u32, _>(20, &&b[..33]).is_err());
    // nothing behind the offset
    assert!(read_next::<u32, _>(36, &b).is_err());
    // the trailing size does not repeat the leading one
    let mut corrupt = owned.clone();
    corrupt[28] = 5;
    let err = read_next::<u32, _>(20, &&corrupt[..]).expect_err("a corrupt entry is rejected");
    assert!(matches!(err.downcast_ref::<FlumeOffsetLogError>(), Some(FlumeOffsetLogError::CorruptLogFile { .. })));
    // the next offset points into the entry itself
    let mut corrupt = owned.clone();
    corrupt[16..20].copy_from_slice(&12u32.to_be_bytes());
    // validate_entry sees the entry without its leading size field: payload, size, next offset
    let err = validate_entry::<u32>(0, 8, &corrupt[4..20]).expect_err("a next offset inside the entry is rejected");
    assert!(matches!(err.downcast_ref::<FlumeOffsetLogError>(), Some(FlumeOffsetLogError::CorruptLogFile { .. })));
}
