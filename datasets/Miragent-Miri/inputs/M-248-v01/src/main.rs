

fn inner(x: &mut i32, f: fn(&mut i32)) {

    f(x)
}

fn main() {
    let owned_value = Box::new(0);
    inner(Box::leak(owned_value), |x| {
        let raw = x as *mut _;
        drop(unsafe { Box::from_raw(raw) });
    });
}
