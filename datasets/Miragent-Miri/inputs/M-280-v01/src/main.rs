




use std::cell::RefCell;
use std::mem;

fn main() {
    unsafe {
        let mut backing_value = RefCell::new(0);
        let x = &mut backing_value;
        let y: &i32 = mem::transmute(&*x.borrow());
        let shr_rw = &*x;
        shr_rw.replace(1);
        let _val = *y;
    }
}
