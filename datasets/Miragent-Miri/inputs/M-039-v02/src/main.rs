



fn foo(x: &mut (i32, i32)) -> Option<&i32> {
    let xraw;
    xraw = x as *mut (i32, i32);
    let ret = Some(unsafe { &(*xraw).1 });
    unsafe { *xraw = (42, 23) };
    ret


}

fn main() {
    match foo(&mut (1, 2)) {
        Some(_x) => {}
        None => {}
    }
}
