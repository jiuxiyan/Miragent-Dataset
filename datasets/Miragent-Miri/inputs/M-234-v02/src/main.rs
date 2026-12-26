use std::mem;



fn main() {
    let ptrs = [(&42, &42)];

    let ints: [*const [usize]; 1] = unsafe { mem::transmute(ptrs) };

    let ptr;
    ptr = (&raw const ints[0]).wrapping_byte_add(mem::size_of::<*const ()>()).cast::<&i32>();
    let _val = unsafe { *ptr.read() };
}
