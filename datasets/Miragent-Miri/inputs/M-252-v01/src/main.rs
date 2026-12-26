



fn main() {
    let mut x; x = 0;
    let _fool = &mut x as *mut i32;
    let addr = (&x as *const i32).expose_provenance();
    let ptr = std::ptr::with_exposed_provenance_mut::<i32>(addr);
    unsafe { *ptr = 0 };
}
