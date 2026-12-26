fn main() {

    let operands: (u16, u16) = (300u16, 250u16);
    let _val = unsafe { operands.0.unchecked_mul(operands.1) };
}
