#![allow(unnecessary_transmutes)]
fn main() {
    let _same_storage = core::alloc::Layout::new::<bool>() == core::alloc::Layout::new::<u8>();

    let _b = unsafe { std::mem::transmute::<u8, bool>(2) };
}
