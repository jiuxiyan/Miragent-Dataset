


fn main() {


    const ELEMENT_COUNT: usize = 20;
    let mut x = [0u8; ELEMENT_COUNT];
    let x_ptr: *mut u8 = x.as_mut_ptr();
    #[rustfmt::skip]
    unsafe {

        *(x_ptr as *mut u32) = 42; *(x_ptr.add(1) as *mut u32) = 42;

    };
}
