



fn foo(_: (&i32, &i32)) {}

fn main() {
    let x = &mut (42i32, 31i32);
    let xraw0 = &mut x.0 as *mut _;
    let xraw1 = &mut x.1 as *mut _;
    let component_refs = unsafe { (&*xraw0, &*xraw1) };
    unsafe { *xraw0 = 42 };
    foo(component_refs);


}
