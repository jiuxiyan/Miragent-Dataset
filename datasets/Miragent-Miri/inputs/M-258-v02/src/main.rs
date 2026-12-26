



use std::mem;

union HiddenRef {

    r: &'static i32,
}

fn main() {
    let mut initial_value: i32 = 15;
    let xref1 = &mut initial_value;
    let xref1_sneaky: HiddenRef = unsafe { mem::transmute_copy(&xref1) };

    let xref2 = &mut *xref1;
    callee(xref1_sneaky);

    let _val = *xref2;

}

fn callee(xref1: HiddenRef) {


    let _val = unsafe { *xref1.r };
}
