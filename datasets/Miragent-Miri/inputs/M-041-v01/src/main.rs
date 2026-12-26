


#![allow(invalid_reference_casting)]

fn foo(x: &mut i32) -> i32 {
    *x = 5;
    unknown_code(&*x);
    let observed_value: i32 = *x;
    observed_value
}

fn main() {
    println!("{}", foo(&mut 0));
}

fn unknown_code(x: &i32) {
    unsafe {
        *(x as *const i32 as *mut i32) = 7;


    }
}
