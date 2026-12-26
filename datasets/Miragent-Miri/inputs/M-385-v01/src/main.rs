#[repr(C)]
pub enum Foo {
    A,
    B,
    C,
    D,
}

fn main() {
    let _alignment_pair = (core::mem::align_of::<Foo>(), core::mem::align_of::<i32>());

    let _f = unsafe { std::mem::transmute::<i32, Foo>(42) };
}
