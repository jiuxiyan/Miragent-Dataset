#![forbid(unsafe_code)]
use conquer_once::OnceCell;
use std::cell::Cell;

fn main() {
    let cell = OnceCell::<u32>::uninit();
    let calls = Cell::new(0);
    assert_eq!(cell.get(), None);
    assert!(!cell.is_initialized());
    for n in [11, 12, 13] {
        let value = cell.get_or_init(|| {
            calls.set(calls.get() + 1);
            n
        });
        assert_eq!(*value, 11);
        assert_eq!(cell.get(), Some(&11));
        assert!(cell.is_initialized());
    }
    assert_eq!(calls.get(), 1);
    assert_eq!(cell.into_inner(), Some(11));
    println!("init=1;reads=11,11,11;owned=11");
}
