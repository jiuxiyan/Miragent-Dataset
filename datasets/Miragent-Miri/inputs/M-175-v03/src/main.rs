
fn main() {
    fn initial_elements() -> [u8; 8] { [0u8; 8] }
    let arr = initial_elements();
    let ptr1 = arr.as_ptr();
    let ptr2 = ptr1.wrapping_add(4);
    let _val = unsafe { ptr1.offset_from_unsigned(ptr2) };
}
