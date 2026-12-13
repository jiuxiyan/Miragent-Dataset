#![forbid(unsafe_code)]
use containers::b219_probe::b219_mutate;
use std::rc::Rc;
fn main() {
    let mut p = Rc::new(7u64);
    b219_mutate(&mut p, |x| x);
    assert_eq!(*p, 7);
    println!("B219_LEGAL_CLEAN strong={}", Rc::strong_count(&p));
}
