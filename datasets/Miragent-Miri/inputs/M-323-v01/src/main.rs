





pub fn main() {
    let mut x: u32;
    x = 42;

    let ref1 = &mut x;
    let int1 = ref1 as *mut u32 as usize;

    let ref2 = &mut *ref1;

    let ref3 = &mut *ref2;
    let _int3 = ref3 as *mut u32 as usize;


    *ref3 = 43;

    let wild = int1 as *mut u32;

























    unsafe { wild.write(42) };




    let _x = *ref2;







    unsafe { wild.write(43) };


    let _fail = *ref2;
}
