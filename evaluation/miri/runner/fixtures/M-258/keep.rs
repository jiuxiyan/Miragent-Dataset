// Preservation tests for M-258.







#[test]
fn keep_a_mut_derived_referent_unchanged() {
    let mut x = -371i32;
    let xref1 = &mut x;
    let sneaky: HiddenRef = unsafe { std::mem::transmute_copy(&xref1) };
    callee(sneaky);
    let through = *xref1;
    let direct = x;
    __miragent_observe("obs1", (through, direct), (-371i32, -371), (0i32, 0));
}


#[test]
fn keep_b_neighbouring_elements_untouched() {
    let mut data = [7i32, -1, 9];
    let xref = &mut data[1];
    let sneaky: HiddenRef = unsafe { std::mem::transmute_copy(&xref) };
    callee(sneaky);
    __miragent_observe("obs2", data, [7i32, -1, 9], [7i32, 0, 9]);
}


#[test]
fn keep_c_heap_boundary_referent_unchanged() {
    let mut heap = Box::new(i32::MIN);
    let xref = &mut *heap;
    for _ in 0..8 {
        let sneaky: HiddenRef = unsafe { std::mem::transmute_copy(&xref) };
        callee(sneaky);
    }
    let through = *xref;
    let direct = *heap;
    __miragent_observe("obs3", (through, direct), (i32::MIN, i32::MIN), (0, 0));
}
