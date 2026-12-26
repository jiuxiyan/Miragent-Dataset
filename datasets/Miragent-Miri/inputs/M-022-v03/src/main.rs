


fn main() {
    let mut local_value = 0u32;
    let x = &mut local_value;
    let p = x as *mut u32;
    foo(x, p);
}

fn foo(a: &mut u32, y: *mut u32) -> u32 {
    *a = 1;
    let _b = &*a;
    unsafe { *y = 2 };


    return *a;
}
