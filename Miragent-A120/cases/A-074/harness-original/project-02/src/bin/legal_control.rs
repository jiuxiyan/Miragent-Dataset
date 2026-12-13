#![forbid(unsafe_code)]
use atom::{Atom, AtomSetOnce};

fn main() {
    // Atom<Box<u32>>: the whole single-threaded public surface both versions spell identically.
    let a: Atom<Box<u32>> = Atom::empty();
    assert!(a.is_none());
    assert!(a.set_if_none(Box::new(11)).is_none());
    assert_eq!(a.take().map(|b| *b), Some(11));
    assert!(a.swap(Box::new(22)).is_none());
    // set_if_none hands the caller's value back once the slot is occupied.
    assert_eq!(a.set_if_none(Box::new(33)).map(|b| *b), Some(33));
    assert_eq!(a.take().map(|b| *b), Some(22));
    drop(a);

    // AtomSetOnce exclusive paths only: no shared `get`/`dup` (see receipt caveat).
    let mut once: AtomSetOnce<Box<u32>> = AtomSetOnce::empty();
    assert!(once.is_none());
    assert!(once.set_if_none(Box::new(7)).is_none());
    assert!(!once.is_none());
    assert_eq!(once.set_if_none(Box::new(8)).map(|b| *b), Some(8));
    let atom = once.into_atom();
    assert_eq!(atom.take().map(|b| *b), Some(7));
    println!("atom legal control clean: 7");
}
