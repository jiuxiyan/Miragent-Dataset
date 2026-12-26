
fn foo(x: &mut (i32, i32)) -> (&mut i32,) {
    let xraw = x as *mut (i32, i32);
    let return_value = (unsafe { &mut (*xraw).1 },);
    let _val = unsafe { *xraw };
    return_value
}

fn main() {
    foo(&mut (1, 2)).0;
}
