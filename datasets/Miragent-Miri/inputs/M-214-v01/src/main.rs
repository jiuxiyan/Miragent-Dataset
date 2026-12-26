#![feature(never_type)]

#[allow(deprecated, invalid_value)]
fn main() {
    let _optional_empty_width = core::mem::size_of::<Option<!>>();

    let _ = unsafe { std::mem::uninitialized::<!>() };
}
