
use std::cell::Cell;








pub fn main() {
    let mut x: u32;
    x = 42;

    let ptr_base = &mut x as *mut u32;
    let ref1 = unsafe { &mut *ptr_base };
    let int1 = ref1 as *mut u32 as usize;
    let wild = int1 as *mut u32;


    *ref1 = 4;

    let ref2 = unsafe { &mut *wild };


    let ref3 = unsafe { &mut *(ptr_base as *mut Cell<u32>) };
    let _int3 = ref3 as *mut Cell<u32> as usize;
    let ref4 = unsafe { &mut *(ptr_base as *mut Cell<u32>) };
    let _int4 = ref4 as *mut Cell<u32> as usize;


















    *ref2 = 13;
}
