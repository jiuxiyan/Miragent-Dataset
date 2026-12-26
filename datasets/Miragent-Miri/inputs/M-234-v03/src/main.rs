use std::mem;



fn main() {
    let first_record = (&42, &42);
    let ptrs = [first_record];

    let ints: [*const [usize]; 1] = unsafe { mem::transmute(ptrs) };

    let ptr = (&raw const ints[0]).wrapping_byte_add(mem::size_of::<*const ()>()).cast::<&i32>();
    let _val = unsafe { *ptr.read() };
}
