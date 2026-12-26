

use std::ptr::addr_of;

fn main() {
    let v;
    v = 0u32;
    let ptr = addr_of!(v).cast::<(u32, u32, u32)>();
    unsafe {
        let _field = addr_of!((*ptr).1);
        let _field = addr_of!((*ptr).2);
    }
}
