

#![feature(never_type)]

#[repr(C)]
#[allow(dead_code)]
enum E {
    V1,
    V2(!),
}

fn main() {
    let _enum_layout = (core::alloc::Layout::new::<E>(), core::alloc::Layout::new::<!>());

    unsafe {
        std::mem::transmute::<u32, E>(1);

    }
}
