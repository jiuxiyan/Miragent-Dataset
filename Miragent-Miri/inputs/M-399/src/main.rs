

#![feature(never_type)]

#[repr(C)]
#[allow(dead_code)]
enum E {
    V1,
    V2(!),
}

fn main() {
    unsafe {
        std::mem::transmute::<u32, E>(1);

    }
}
