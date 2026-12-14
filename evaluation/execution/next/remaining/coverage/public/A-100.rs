#![forbid(unsafe_code)]
use once_cell::unsync::OnceCell;
use std::rc::Rc;

fn main() {
    let item = Rc::new(String::from("orchard"));
    {
        let slot = OnceCell::new();
        assert!(slot.get().is_none());
        slot.set(item.clone()).expect("first insertion");
        let left = slot.get().expect("stored");
        let right = slot.get().expect("retained");
        assert_eq!(left.as_str(), "orchard");
        assert!(Rc::ptr_eq(left, &item) && Rc::ptr_eq(right, left));
        assert_eq!(Rc::strong_count(&item), 2);
    }
    assert_eq!(Rc::strong_count(&item), 1);
    println!("stored=orchard owners=1");
}
