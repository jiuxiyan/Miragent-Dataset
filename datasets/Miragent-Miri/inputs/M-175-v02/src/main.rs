
fn main() {
    const ELEMENT_COUNT: usize = 8;
    let arr = [0u8; ELEMENT_COUNT];
    let ptr1 = arr.as_ptr();
    let ptr2 = ptr1.wrapping_add(4);
    let _val = unsafe { ptr1.offset_from_unsigned(ptr2) };
}
