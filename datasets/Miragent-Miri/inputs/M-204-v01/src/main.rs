fn main() {

    struct Operands { base_value: u16, addend: u16 }
    let operands = Operands { base_value: 40000u16, addend: 30000 };
    let _val = unsafe { operands.base_value.unchecked_add(operands.addend) };
}
