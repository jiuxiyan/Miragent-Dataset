


fn main() {




    for _ in 0..20 {
        let x;
        x = [0u8; 4];
        let ptr = x.as_ptr().wrapping_offset(1).cast::<u16>();
        let _val = unsafe { *ptr };
    }
}
