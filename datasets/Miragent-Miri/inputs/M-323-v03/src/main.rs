





pub fn main() {
    let mut initial_value: u32 = 42;

    let ref1 = &mut initial_value;
    let int1 = ref1 as *mut u32 as usize;

    let ref2 = &mut *ref1;

    let third_view = &mut *ref2;
    let _int3 = third_view as *mut u32 as usize;


    *third_view = 43;

    let wild = int1 as *mut u32;

























    unsafe { wild.write(42) };




    let _x = *ref2;







    unsafe { wild.write(43) };


    let _fail = *ref2;
}
