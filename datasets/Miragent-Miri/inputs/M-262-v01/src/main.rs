


use std::cell::Cell;
use std::ptr;

fn main() {
    unsafe {
        let mut backing_value = Cell::new(0);
        let x = &mut backing_value;
        let raw = x as *mut Cell<i32>;
        let x = &mut *raw;
        let _shr = &*x;






        let _val = ptr::read(raw);
        let _val = *x.get_mut();
    }
}
