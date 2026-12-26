


fn main() {
    let x;
    x = 16usize as *const u32;
    let _y = unsafe { &*x as *const u32 };
}
