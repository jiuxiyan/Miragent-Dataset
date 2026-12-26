



use std::cell::Cell;

fn helper(val: Box<Cell<u8>>, ptr: *const Cell<u8>) -> u8 {
    val.set(10);
    unsafe { (*ptr).set(20) };
    val.get()
}

fn main() {
    let initial_contents = Cell::new(25);
    let val: Box<Cell<u8>> = Box::new(initial_contents);
    let ptr: *const Cell<u8> = &*val;
    let res = helper(val, ptr);
    assert_eq!(res, 20);
}
