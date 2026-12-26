



fn foo(x: &mut (i32, i32)) -> Option<&i32> {
    let xraw = x as *mut (i32, i32);
    let ret = Some(unsafe { &(*xraw).1 });
    unsafe { *xraw = (42, 23) };
    ret


}

fn main() {
    let mut argument_pair = (1, 2);
    match foo(&mut argument_pair) {
        Some(_x) => {}
        None => {}
    }
}
