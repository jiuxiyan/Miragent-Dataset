


fn main() {




    let mut repetitions = 0..20;
    while let Some(_) = repetitions.next() {
        let x = [0u8; 4];
        let ptr = x.as_ptr().wrapping_offset(1).cast::<u16>();
        let _val = unsafe { *ptr };
    }
}
