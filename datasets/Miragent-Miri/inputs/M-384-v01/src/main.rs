



use std::mem;

#[repr(C)]
pub enum Foo {
    A,
    B,
    C,
    D,
}

fn main() {
    let local_binding = unsafe { std::mem::transmute::<i32, Foo>(42) };
    let _val = mem::discriminant(&local_binding);
}
