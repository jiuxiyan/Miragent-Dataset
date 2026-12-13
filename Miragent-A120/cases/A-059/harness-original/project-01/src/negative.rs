#![forbid(unsafe_code)]
use dashmap::DashMap;

fn keep_reference_after_guard(map: &DashMap<u64, String>) -> &String {
    let guard = map.get(&1).expect("entry exists");
    guard.value()
}

fn main() {
    let map = DashMap::new();
    map.insert(1, String::from("original"));
    let escaped = keep_reference_after_guard(&map);
    map.insert(2, String::from("second"));
    for i in 100..200 {
        map.insert(i, String::from("pressure"));
    }
    println!("B226_ESCAPED_READ={}", escaped);
}
