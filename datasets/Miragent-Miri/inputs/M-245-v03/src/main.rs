


use std::ptr;
use std::rc::{Rc, Weak};


fn main() {
    fn shared_box(value: i32) -> Rc<Box<i32>> { Rc::new(Box::new(value)) }
    let strong = shared_box(42);
    let weak = Rc::downgrade(&strong);

    assert!(ptr::eq(&*strong, Weak::as_ptr(&weak)));

    assert_eq!(42, **unsafe { &*Weak::as_ptr(&weak) });

    drop(strong);


    assert_eq!(42, **unsafe { &*Weak::as_ptr(&weak) });
}
