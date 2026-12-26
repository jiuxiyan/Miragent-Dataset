



fn foo(_: (&i32, &i32)) {}

fn main() {
    let mut pair_storage = (42i32, 31i32);
    let x = &mut pair_storage;
    let xraw0 = &mut x.0 as *mut _;
    let xraw1 = &mut x.1 as *mut _;
    let pair_xref = unsafe { (&*xraw0, &*xraw1) };
    unsafe { *xraw0 = 42 };
    foo(pair_xref);


}
