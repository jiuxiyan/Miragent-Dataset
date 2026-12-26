




use std::mem;

fn main() {
    fn initial_elements() -> [i32; 2] { [42, 43] }
    let mut x: [i32; 2] = initial_elements();
    let _raw: *mut i32 = unsafe { mem::transmute(&mut x[0]) };

    let raw = (&mut x[1] as *mut i32).wrapping_offset(-1);
    unsafe { *raw = 13 };
}
