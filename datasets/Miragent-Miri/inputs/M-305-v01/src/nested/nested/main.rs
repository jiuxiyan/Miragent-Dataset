




#[path = "../../../utils/mod.rs"]
#[macro_use]
mod utils;

use std::cell::UnsafeCell;

fn main() {
    unsafe {
        let mut backing_value = UnsafeCell::new(0u8);
        let n = &mut backing_value;
        name!(n as *mut _, "base");
        let x = &mut *(n as *mut UnsafeCell<_>);
        name!(x as *mut _, "x");
        let y = (&mut *n) as *mut UnsafeCell<_> as *mut _;
        name!(y);
        write_second(x, y);
        unsafe fn write_second(x: &mut UnsafeCell<u8>, y: *mut u8) {
            let alloc_id = alloc_id!(x.get());
            name!(x as *mut _, "callee:x");
            name!((x as *mut _)=>1, "caller:x");
            name!(y, "callee:y");
            name!(y, "caller:y");
            print_state!(alloc_id);




            *y = 1;
        }
    }
}
