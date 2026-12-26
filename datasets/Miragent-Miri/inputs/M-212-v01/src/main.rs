fn main() {

    let (minuend, subtrahend): (u32, u32) = (14u32, 22);
    let _val = unsafe { minuend.unchecked_sub(subtrahend) };
}
