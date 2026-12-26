


use std::ptr;
use std::rc::{Rc, Weak};


fn main() {
    let strong;
    strong = Rc::new(Box::new(42));
    let weak = Rc::downgrade(&strong);

    assert!(ptr::eq(&*strong, Weak::as_ptr(&weak)));

    assert_eq!(42, **unsafe { &*Weak::as_ptr(&weak) });

    drop(strong);


    assert_eq!(42, **unsafe { &*Weak::as_ptr(&weak) });
}
