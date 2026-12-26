



fn main() {
    unsafe {
        let mut bytes: [u8; 4];
        bytes = [0u8, 1, 2, 3];
        let data = &mut bytes;
        let raw = data.as_mut_ptr();
        stuff(&mut *raw, raw);
    }
}

unsafe fn stuff(x: &mut u8, y: *mut u8) {
    let xraw = x as *mut u8;

    *y.add(1) = 42;

    let _val = *xraw.add(2);

    let _val = *xraw.add(3);
    *y.add(3) = 42;
}
