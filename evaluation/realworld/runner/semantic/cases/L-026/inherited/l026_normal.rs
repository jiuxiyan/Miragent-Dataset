// Normal behaviour of ordnung's compact::Vec that the fix has to keep.
use ordnung::compact::Vec as CompactVec;
use std::iter::FromIterator;

#[test]
fn push_remove_and_index_keep_order() {
    let mut v = CompactVec::new();
    for i in 0..8 {
        v.push(format!("item_{}", i));
    }
    assert_eq!(v.remove(0), "item_0");
    assert_eq!(v.remove(6), "item_7");
    assert_eq!(v.remove(3), "item_4");
    let items: Vec<&str> = v.iter().map(|s| s.as_str()).collect();
    assert_eq!(items, ["item_1", "item_2", "item_3", "item_5", "item_6"]);
    assert_eq!(v.len(), 5);
    assert!(v.capacity() >= 5);
    assert_eq!(v[4], "item_6");
}

#[test]
fn clear_releases_content_and_keeps_capacity() {
    let mut v = CompactVec::with_capacity(16);
    for i in 0..16 {
        v.push(vec![i as u8; 4]);
    }
    let capacity = v.capacity();
    v.clear();
    assert!(v.is_empty());
    assert_eq!(v.capacity(), capacity);
    v.push(vec![7; 2]);
    assert_eq!(v.len(), 1);
    assert_eq!(v[0], vec![7, 7]);
    v.clear();
    v.clear();
    assert!(v.is_empty());
}

#[test]
fn pop_iteration_and_conversion() {
    let mut v: CompactVec<u32> = CompactVec::from_iter(0..10);
    assert_eq!(v.len(), 10);
    assert_eq!(v.pop(), Some(9));
    assert_eq!(v.pop(), Some(8));
    assert_eq!(v.len(), 8);
    assert_eq!(v.iter().sum::<u32>(), 28);
    let plain: Vec<u32> = v.into_iter().collect();
    assert_eq!(plain, (0..8).collect::<Vec<u32>>());
    let mut w = CompactVec::new();
    assert_eq!(w.pop(), None);
    w.push(1);
    w.push(2);
    let copied = w.clone();
    assert_eq!(copied.len(), 2);
    assert_eq!(&*copied, &[1, 2]);
}
