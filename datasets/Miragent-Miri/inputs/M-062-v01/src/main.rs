#[allow(deref_nullptr)]
fn main() {
    let _slot_layout = core::alloc::Layout::new::<*mut i32>().extend(core::alloc::Layout::new::<i32>());

    unsafe { *std::ptr::null_mut() = 0i32 };
}
