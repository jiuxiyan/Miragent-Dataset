fn main() {
    let operands: (i64, u32) = (1i64, 64);
    unsafe {
        let _n = operands.0.unchecked_shr(operands.1);

    }
}
