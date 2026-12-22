//! Miri test for CVE-2020-35891
//! Vulnerability: ordnung compact::Vec::remove() is not panic-safe and
//! causes double-free when index > length is provided.
//! Affected: all versions of ordnung

extern crate ordnung;

use ordnung::compact::Vec as CompactVec;

#[test]
fn test_compact_vec_remove_valid() {
    let mut v = CompactVec::new();
    for i in 0..10 {
        v.push(format!("item_{}", i));
    }

    let removed = v.remove(5);
    assert_eq!(removed, "item_5");
    assert_eq!(v.len(), 9);
}

#[test]
fn test_compact_vec_remove_first() {
    let mut v = CompactVec::new();
    v.push(String::from("first"));
    v.push(String::from("second"));
    v.push(String::from("third"));

    let removed = v.remove(0);
    assert_eq!(removed, "first");
    assert_eq!(v.len(), 2);
    assert_eq!(v[0], "second");
}

#[test]
fn test_compact_vec_remove_last() {
    let mut v = CompactVec::new();
    v.push(Box::new(1));
    v.push(Box::new(2));
    v.push(Box::new(3));

    let removed = v.remove(2);
    assert_eq!(*removed, 3);
    assert_eq!(v.len(), 2);
}

#[test]
fn test_compact_vec_remove_all() {
    let mut v = CompactVec::new();
    for i in 0..5 {
        v.push(vec![i as u8; 10]);
    }

    while v.len() > 0 {
        v.remove(0);
    }
    assert!(v.is_empty());
}

#[test]
fn test_compact_vec_push_after_remove() {
    let mut v = CompactVec::new();
    for i in 0..10 {
        v.push(String::from(format!("v{}", i)));
    }

    v.remove(3);
    v.remove(3);
    assert_eq!(v.len(), 8);

    v.push(String::from("new_item"));
    assert_eq!(v.len(), 9);
}

#[test]
fn test_compact_vec_drop_after_removes() {
    let mut v = CompactVec::new();
    for i in 0..20 {
        v.push((Box::new(i), vec![i; 5]));
    }

    for _ in 0..10 {
        v.remove(0);
    }

    assert_eq!(v.len(), 10);
    drop(v);
}
