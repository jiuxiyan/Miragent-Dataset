


#[path = "../../../utils/mod.rs"]
#[macro_use]
mod utils;



fn main() {
    unsafe {
        let mut backing_value = 0u8;
        let n = &mut backing_value;
        name!(n);
        let x = &mut *(n as *mut _);
        name!(x);
        let y = (&mut *n) as *mut _;
        name!(y);
        write_second(x, y);
        unsafe fn write_second(x: &mut u8, y: *mut u8) {
            let alloc_id = alloc_id!(x);
            name!(x, "callee:x");
            name!(x=>1, "caller:x");
            name!(y, "callee:y");
            name!(y, "caller:y");
            print_state!(alloc_id);




            *y = 0;
        }
    }
}
