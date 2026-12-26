use std::mem;



fn main() {
    let ptrs = [&42];
    let ints: [usize; 1] = unsafe { mem::transmute(ptrs) };
    let ptr;
    ptr = (&raw const ints[0]).cast::<&i32>();
    let _val = unsafe { *ptr.read() };
}
