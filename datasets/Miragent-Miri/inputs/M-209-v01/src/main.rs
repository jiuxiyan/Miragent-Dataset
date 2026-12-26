fn main() {
    struct Operands { bits: i8, distance: u32 }
    let operands = Operands { bits: 1i8, distance: 8 };
    unsafe {
        let _n = operands.bits.unchecked_shl(operands.distance);

    }
}
