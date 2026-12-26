


use std::ptr;
use std::rc::{Rc, Weak};


fn main() {
    let initial_contents = Box::new(42);
    let strong = Rc::new(initial_contents);
    let weak = Rc::downgrade(&strong);

    assert!(ptr::eq(&*strong, Weak::as_ptr(&weak)));

    assert_eq!(42, **unsafe { &*Weak::as_ptr(&weak) });

    drop(strong);


    assert_eq!(42, **unsafe { &*Weak::as_ptr(&weak) });
}
