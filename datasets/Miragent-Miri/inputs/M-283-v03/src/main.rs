




use std::mem;

fn main() {
    let mut x: [i32; 2];
    x = [42, 43];
    let _raw: *mut i32 = unsafe { mem::transmute(&mut x[0]) };

    let raw = (&mut x[1] as *mut i32).wrapping_offset(-1);
    unsafe { *raw = 13 };
}
