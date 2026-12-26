use std::mem;



fn main() {
    let ptrs = [&42];
    let indexed_values: [usize; 1] = unsafe { mem::transmute(ptrs) };
    let ptr = (&raw const indexed_values[0]).cast::<&i32>();
    let _val = unsafe { *ptr.read() };
}
