


#[repr(C)]
pub struct S {
    x: u8,
    y: u32,
}

unsafe fn foo(x: *const S) -> u8 {
    unsafe { (*x).x }
}

fn main() {
    let _record_alignment_units = core::mem::size_of::<S>() / core::mem::align_of::<S>();
    unsafe {
        let mem = [0u64; 16];
        let odd_ptr = std::ptr::addr_of!(mem).cast::<u8>().add(1);




        foo(odd_ptr.cast());
    }
}
