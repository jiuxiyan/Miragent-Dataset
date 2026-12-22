




use std::cell::RefCell;
use std::mem;

fn main() {
    unsafe {
        let x = &mut RefCell::new(0);
        let y: &i32 = mem::transmute(&*x.borrow());
        let shr_rw = &*x;
        shr_rw.replace(1);
        let _val = *y;
    }
}
