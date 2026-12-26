

fn main() {
    let _pointer_slot = core::alloc::Layout::new::<(*const u8, isize)>();


    unsafe {
        let _val = (1 as *mut u8).offset(1);
    }
}
