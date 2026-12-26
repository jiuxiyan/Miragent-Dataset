








fn foo(x: &mut (i32, i32)) -> &mut i32 {
    let xraw = x as *mut (i32, i32);
    let ret = unsafe { &mut (*xraw).1 };
    *ret = *ret;
    let _val = unsafe { *xraw };
    ret
}

fn main() {
    let mut pair_storage = (1, 2);
    let arg = &mut pair_storage;
    let ret = foo(arg);
    *ret = 3;
}
