#![forbid(unsafe_code)]
use containers::b219_probe::b219_mutate;
use std::panic::{catch_unwind, AssertUnwindSafe};
use std::rc::Rc;
fn main() {
    let r = catch_unwind(AssertUnwindSafe(|| {
        let mut p = Rc::new(9u64);
        b219_mutate(&mut p, |_x: Rc<u64>| -> Rc<u64> { panic!("b219-trigger") });
    }));
    assert!(r.is_err());
    println!("B219_NEGATIVE_UNWIND_CAUGHT");
}
