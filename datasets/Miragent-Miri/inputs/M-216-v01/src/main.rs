#[allow(deprecated, invalid_value)]
fn main() {
    let _callback_widths = (core::mem::size_of::<fn()>(), core::mem::size_of::<Option<fn()>>());

    let _ = unsafe { std::mem::zeroed::<fn()>() };
}
