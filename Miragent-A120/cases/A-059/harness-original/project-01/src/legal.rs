#![forbid(unsafe_code)]
use dashmap::DashMap;

fn main() {
    let map = DashMap::new();
    map.insert(1, String::from("original"));
    {
        let guard = map.get(&1).expect("entry exists");
        assert_eq!(guard.value(), "original");
    }
    map.insert(2, String::from("second"));
    {
        let guard = map.get(&2).expect("entry exists");
        assert_eq!(guard.value(), "second");
    }
    println!("B226_LEGAL_CLEAN");
}
