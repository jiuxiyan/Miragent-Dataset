
fn foo(x: &mut (i32, i32)) -> (&mut i32,) {
    let xraw;
    xraw = x as *mut (i32, i32);
    let ret = (unsafe { &mut (*xraw).1 },);
    let _val = unsafe { *xraw };
    ret
}

fn main() {
    foo(&mut (1, 2)).0;
}
