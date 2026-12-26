

fn main() {
    let x;
    x = 3u8;
    let xref = &x;
    let xref_wrong_type: &bool = unsafe { std::mem::transmute(xref) };
    let _val = *xref_wrong_type;
}
