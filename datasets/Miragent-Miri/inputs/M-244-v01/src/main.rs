

fn main() {
    let x;
    x = 22;
    let ptr = &x as *const _ as *const u8;
    let roundtrip = std::ptr::without_provenance::<u8>(ptr as usize);

    let _ = unsafe { roundtrip.offset(1) };
}
