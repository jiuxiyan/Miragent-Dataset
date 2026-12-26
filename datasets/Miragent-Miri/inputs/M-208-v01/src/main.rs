fn main() {

    struct Operands { factor: i32, multiplier: i32 }
    let operands = Operands { factor: 1_000_000_000i32, multiplier: -4 };
    let _val = unsafe { operands.factor.unchecked_mul(operands.multiplier) };
}
