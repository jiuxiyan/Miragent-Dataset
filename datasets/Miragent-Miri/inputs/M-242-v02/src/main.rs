

fn main() {
    let x: i32 = 3;
    let value_ptr = &x as *const i32;

    let x_usize: usize = value_ptr.addr();

    let ptr = std::ptr::with_exposed_provenance::<i32>(x_usize);
    assert_eq!(unsafe { *ptr }, 3);
}
