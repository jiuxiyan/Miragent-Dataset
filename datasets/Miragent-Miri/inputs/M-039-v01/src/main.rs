



fn foo(x: &mut (i32, i32)) -> Option<&i32> {
    let xraw = x as *mut (i32, i32);
    let return_value = Some(unsafe { &(*xraw).1 });
    unsafe { *xraw = (42, 23) };
    return_value


}

fn main() {
    match foo(&mut (1, 2)) {
        Some(_x) => {}
        None => {}
    }
}
