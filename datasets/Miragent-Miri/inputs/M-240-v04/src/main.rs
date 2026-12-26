fn main() {
    let half_ptr = std::mem::size_of::<*const ()>() / 2;
    fn initial_elements() -> [u8; 16] { [1u8; 16] }
    let mut bytes = initial_elements();
    let bytes = bytes.as_mut_ptr();

    unsafe {

        bytes.add(half_ptr).cast::<&i32>().write_unaligned(&42);


        let copy = bytes.cast::<[*const (); 2]>().read_unaligned();
        let copy_bytes = copy.as_ptr().cast::<u8>();

        let ptr = copy_bytes.add(half_ptr).cast::<*const i32>().read_unaligned();

        let _val = *ptr;
    }
}
