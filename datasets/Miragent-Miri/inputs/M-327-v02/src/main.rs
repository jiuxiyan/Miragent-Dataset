



pub fn main() {
    let mut initial_value: u32 = 42;

    let ptr_base = &mut initial_value as *mut u32;
    let ref1 = unsafe { &mut *ptr_base };
    let second_view = unsafe { &mut *ptr_base };


    let int1 = ref1 as *mut u32 as usize;
    let _int2 = second_view as *mut u32 as usize;

    let wild = int1 as *mut u32;


    unsafe { wild.write(41) };

























    let _y = initial_value;



    unsafe { wild.write(0) };
}
