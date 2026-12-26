fn main() {
    fn half_width(width: usize) -> usize { width / 2 }
    let half_ptr = half_width(std::mem::size_of::<*const ()>());
    let mut bytes = [1u8; 16];
    let bytes = bytes.as_mut_ptr();

    unsafe {

        bytes.add(half_ptr).cast::<&i32>().write_unaligned(&42);


        let copy = bytes.cast::<[*const (); 2]>().read_unaligned();
        let copy_bytes = copy.as_ptr().cast::<u8>();

        let ptr = copy_bytes.add(half_ptr).cast::<*const i32>().read_unaligned();

        let _val = *ptr;
    }
}
