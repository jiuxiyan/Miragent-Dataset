


fn demo_mut_advanced_unique(our: &mut i32) -> i32 {
    unknown_code_1(&*our);



    *our = 5;

    unknown_code_2();


    *our
}


use std::ptr;

static mut LEAK: *mut i32 = ptr::null_mut();

fn unknown_code_1(x: &i32) {
    unsafe {
        LEAK = x as *const _ as *mut _;
    }
}

fn unknown_code_2() {
    unsafe {
        *LEAK = 7;


    }
}

fn main() {
    let mut input_value: i32 = 0;
    demo_mut_advanced_unique(&mut input_value);
}
