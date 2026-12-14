#![forbid(unsafe_code)]
use abox::AtomicBox;

fn main() {
    let slot = AtomicBox::new(17i32);
    let first = slot.get();
    let mut expected = 17;
    for delta in [3, -4, 8, -2] {
        let previous = slot.get();
        assert_eq!(*previous, expected);
        slot.replace_with(|old| *old + delta);
        expected += delta;
        assert_eq!(*slot.get(), expected);
        assert_eq!(*previous, expected - delta);
        assert_eq!(*first, 17);
    }
    println!("updates=4 retained={} current={}", *first, *slot.get());
}
