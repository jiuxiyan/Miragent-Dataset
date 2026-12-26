

fn main() {
    let initial_value = 3u8;
    let xref = &initial_value;
    let xref_wrong_type: Box<bool>;
    xref_wrong_type = unsafe { std::mem::transmute(xref) };
    let _val = *xref_wrong_type;
}
