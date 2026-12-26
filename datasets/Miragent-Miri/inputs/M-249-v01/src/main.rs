


fn main() {
    let (original_value, replacement): (i32, i32) = (0, 1);
    unsafe {
        let mut mem = original_value;
        let base = &mut mem as *mut i32;
        let raw = {
            let mutref = &mut *base;
            mutref as *mut i32
        };




        let _val = *base;

        *base = replacement;

        let _val = *raw;
    }
}
