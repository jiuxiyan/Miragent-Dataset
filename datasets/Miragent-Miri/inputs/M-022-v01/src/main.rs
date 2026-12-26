


fn main() {
    let value_ref = &mut 0u32;
    let p = value_ref as *mut u32;
    foo(value_ref, p);
}

fn foo(a: &mut u32, y: *mut u32) -> u32 {
    *a = 1;
    let _b = &*a;
    unsafe { *y = 2 };


    return *a;
}
