


fn main() {


    fn filled_array<T: Copy, const N: usize>(item: T) -> [T; N] { [item; N] }
    let mut x = filled_array::<_, 20>(0u8);
    let x_ptr: *mut u8 = x.as_mut_ptr();
    #[rustfmt::skip]
    unsafe {

        *(x_ptr as *mut u32) = 42; *(x_ptr.add(1) as *mut u32) = 42;

    };
}
