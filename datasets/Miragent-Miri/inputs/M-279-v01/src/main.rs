



use std::cell::Cell;
use std::mem;

fn main() {
    unsafe {
        let mut backing_value = Cell::new(0);
        let x = &mut backing_value;
        let y: &mut Cell<i32> = mem::transmute(&mut *x);
        let shr_rw = &*x;
        shr_rw.set(1);
        y.get_mut();
    }
}
