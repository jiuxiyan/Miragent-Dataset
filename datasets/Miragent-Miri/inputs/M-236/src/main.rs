use std::{mem, ptr};

const PTR_SIZE: usize = mem::size_of::<&i32>();

fn main() {
    unsafe {
        let ptr = &0 as *const i32;
        let arr = [ptr; 2];




        let mut target_arr = [ptr::null::<i32>(); 3];
        let target = target_arr.as_mut_ptr().cast::<u8>();
        target.add(PTR_SIZE / 2).cast::<[*const i32; 2]>().write_unaligned(arr);


        let strange_ptr = target_arr[1];
        assert_eq!(*strange_ptr.with_addr(ptr.addr()), 0);
    }
}
