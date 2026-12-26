
fn foo(x: &mut (i32, i32)) -> Option<&mut i32> {
    let xraw = x as *mut (i32, i32);
    let ret = unsafe { &mut (*xraw).1 };
    let ret = Some(ret);
    let _val = unsafe { *xraw };
    ret
}

fn main() {
    let Some(_x) = foo(&mut (1, 2)) else { return; };
}
