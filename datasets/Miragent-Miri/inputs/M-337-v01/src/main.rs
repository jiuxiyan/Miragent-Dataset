


fn inner(x: &mut i32, f: fn(usize)) {



    f(x as *mut i32 as usize)
}

fn main() {
    let owned_value = Box::new(0);
    inner(Box::leak(owned_value), |raw| {
        drop(unsafe { Box::from_raw(raw as *mut i32) });
    });
}
