



use std::cell::Cell;
use std::mem;

fn main() {
    unsafe {
        let x = &mut Cell::new(0);
        let y: &mut Cell<i32> = mem::transmute(&mut *x);
        let shr_rw = &*x;
        shr_rw.set(1);
        y.get_mut();
    }
}
