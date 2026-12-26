


fn inner(x: &mut i32, f: fn(usize)) {



    f(x as *mut i32 as usize)
}

fn main() {
    inner(Box::leak(Box::new(0)), |raw| {
        drop(unsafe { Box::from_raw(raw as *mut i32) });
    });
}
