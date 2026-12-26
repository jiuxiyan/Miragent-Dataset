


#[repr(C, align(16))]
#[derive(Default, Copy, Clone)]
pub struct Aligned {
    _pad: [u8; 11],
    packed: Packed,
}
#[repr(C, packed)]
#[derive(Default, Copy, Clone)]
pub struct Packed {
    _pad: [u8; 5],
    x: u8,
}

unsafe fn foo(x: *const Aligned) -> u8 {
    unsafe { (*x).packed.x }
}

fn main() {
    unsafe {
        let mem;
        mem = [Aligned::default(); 16];
        let odd_ptr = std::ptr::addr_of!(mem).cast::<u8>().add(1);



        foo(odd_ptr.cast());
    }
}
