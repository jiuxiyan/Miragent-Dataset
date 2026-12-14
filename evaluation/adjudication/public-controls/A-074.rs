#![forbid(unsafe_code)]
// Additional public control. All operations are sequential, on owned values.
use atom::{Atom, AtomSetOnce};

fn main() {
    let slot: Atom<Box<u32>> = Atom::empty();
    let mut sum = 0;
    for n in [3u32, 7, 11, 17] {
        assert!(slot.is_none());
        assert!(slot.set_if_none(Box::new(n)).is_none());
        let refused = slot.set_if_none(Box::new(n + 1)).map(|p| *p);
        assert_eq!(refused, Some(n + 1));
        let old = slot.swap(Box::new(n + 2)).map(|p| *p);
        assert_eq!(old, Some(n));
        let current = slot.take().map(|p| *p);
        assert_eq!(current, Some(n + 2));
        assert!(slot.take().is_none());
        sum += current.unwrap();
    }
    let mut once: AtomSetOnce<Box<u32>> = AtomSetOnce::empty();
    assert!(once.set_if_none(Box::new(sum)).is_none());
    for n in [1u32, 2, 3] {
        assert_eq!(once.set_if_none(Box::new(n)).map(|p| *p), Some(n));
    }
    let converted = once.into_atom();
    let held = converted.take().map(|p| *p);
    assert_eq!(held, Some(46));
    assert!(converted.is_none());
    println!("rounds=4 held={}", held.unwrap());
}
