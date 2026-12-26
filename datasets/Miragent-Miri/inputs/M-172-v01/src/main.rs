fn main() {
    let _element_and_distance = (core::mem::size_of::<u8>(), core::mem::size_of::<isize>());

    unsafe {
        (&1_u8 as *const u8).offset_from(&2_u8);
    }
}
