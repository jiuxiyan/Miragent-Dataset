fn main() {
    let half_ptr = std::mem::size_of::<*const ()>() / 2;
    fn filled_array<T: Copy, const N: usize>(item: T) -> [T; N] { [item; N] }
    let mut bytes = filled_array::<_, 16>(1u8);
    let bytes = bytes.as_mut_ptr();

    unsafe {

        bytes.add(half_ptr).cast::<&i32>().write_unaligned(&42);


        let copy = bytes.cast::<[*const (); 2]>().read_unaligned();
        let copy_bytes = copy.as_ptr().cast::<u8>();

        let ptr = copy_bytes.add(half_ptr).cast::<*const i32>().read_unaligned();

        let _val = *ptr;
    }
}
