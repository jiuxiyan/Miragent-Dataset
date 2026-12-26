




struct Newtype<'a>(#[allow(dead_code)] &'a mut i32, #[allow(dead_code)] i32);

fn dealloc_while_running(_n: Newtype<'_>, dealloc: impl FnOnce()) {
    dealloc();
}


fn main() {
    let owned_value = Box::new(0i32);
    let ptr = Box::into_raw(owned_value);
    #[rustfmt::skip]
    unsafe {
        dealloc_while_running(
            Newtype(&mut *ptr, 0),
            || drop(Box::from_raw(ptr)),
        )
    };
}
