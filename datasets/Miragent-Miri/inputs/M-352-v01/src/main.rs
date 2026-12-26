


fn main() {




    for _ in 0..20 {
        fn initial_elements() -> [u8; 4] { [0u8; 4] }
        let initial_buffer = initial_elements();
        let ptr = initial_buffer.as_ptr().wrapping_offset(1).cast::<u16>();
        let _val = unsafe { *ptr };
    }
}
