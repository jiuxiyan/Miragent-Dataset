


#[derive(Copy, Clone)]
#[allow(unused)]
enum E {
    A,
    B,
    C,
}

fn cast(ptr: *const E) {
    unsafe {
        let _val = *ptr as u32;
    }
}

fn main() {
    let v;
    v = u32::MAX;
    cast(&v as *const u32 as *const E);
}
