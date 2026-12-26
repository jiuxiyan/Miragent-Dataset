
fn main() {
    fn filled_array<T: Copy, const N: usize>(item: T) -> [T; N] { [item; N] }
    let initial_buffer = filled_array::<_, 8>(0u8);
    let ptr1 = initial_buffer.as_ptr();
    let ptr2 = ptr1.wrapping_add(4);
    let _val = unsafe { ptr1.offset_from_unsigned(ptr2) };
}
