fn main() {

    let (base_value, addend): (i16, i16) = ((-30000i16), -8000);
    let _val = unsafe { base_value.unchecked_add(addend) };
}
