#![forbid(unsafe_code)]
extern crate linked_hash_map;
use linked_hash_map::LinkedHashMap;

#[test]
fn b103_empty_map_non_consuming_apis_are_normal() {
    let mut map: LinkedHashMap<u64, u64> = LinkedHashMap::new();
    assert!(map.is_empty());
    assert_eq!(map.len(), 0);
    assert_eq!(map.get(&1), None);
    assert_eq!(map.iter().next(), None);
    assert_eq!(map.keys().next(), None);
    assert_eq!(map.values().next(), None);
    assert_eq!(map.remove(&1), None);
    assert!(map.is_empty());
    drop(map);
    eprintln!("B103_EMPTY_MAP_NORMAL_API_PASS");
}
