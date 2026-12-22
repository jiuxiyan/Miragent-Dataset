


fn main() {
    unsafe {
        let mut mem = 0;
        let base = &mut mem as *mut i32;
        let raw = {
            let mutref = &mut *base;
            mutref as *mut i32
        };




        let _val = *base;

        *base = 1;

        let _val = *raw;
    }
}
