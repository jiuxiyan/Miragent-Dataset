





pub fn main() {
    let ref1 = &mut 42u32;
    let int1 = ref1 as *mut u32 as usize;

    let second_view = &mut *ref1;

    let ref3 = &mut *second_view;
    let _int3 = ref3 as *mut u32 as usize;


    *ref3 = 43;

    let wild = int1 as *mut u32;

























    unsafe { wild.write(42) };




    let _x = *second_view;







    unsafe { wild.write(43) };


    let _fail = *second_view;
}
