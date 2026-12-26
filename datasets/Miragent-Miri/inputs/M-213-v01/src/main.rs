fn main() {

    struct Operands { minuend: i16, subtrahend: i16 }
    let operands = Operands { minuend: 30000i16, subtrahend: -7000 };
    let _val = unsafe { operands.minuend.unchecked_sub(operands.subtrahend) };
}
