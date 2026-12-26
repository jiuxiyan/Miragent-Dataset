



use std::cell::Cell;

fn helper(val: Box<Cell<u8>>, ptr: *const Cell<u8>) -> u8 {
    val.set(10);
    unsafe { (*ptr).set(20) };
    val.get()
}

fn main() {
    fn boxed_cell(value: u8) -> Box<Cell<u8>> { Box::new(Cell::new(value)) }
    let val: Box<Cell<u8>> = boxed_cell(25);
    let ptr: *const Cell<u8> = &*val;
    let res = helper(val, ptr);
    assert_eq!(res, 20);
}
