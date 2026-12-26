


fn main() {


    fn initial_elements() -> [u32; 2] { [2u32, 3] }
    let x = initial_elements();
    let x = (x.as_ptr() as *const u8).wrapping_offset(3) as *const u32;


    let _x = unsafe { *x };
}
