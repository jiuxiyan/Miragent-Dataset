



fn foo(x: &mut (i32, i32)) -> &i32 {
    let xraw = x as *mut (i32, i32);
    let ret = unsafe { &(*xraw).1 };
    unsafe { *xraw = (42, 23) };
    ret


}

fn main() {
    let mut argument_pair = (1, 2);
    foo(&mut argument_pair);
}
