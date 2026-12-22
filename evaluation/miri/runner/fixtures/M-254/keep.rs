// Preservation tests for M-254.






#[test]
fn keep_a_inner_preserves_slice() {
    let mut data = [3, -1, 4];
    let mut t = Thing { sli: &mut data };
    inner(&mut t);
    __miragent_observe("obs1", data, [3, -1, 4], [0, -1, 4]);
}


#[test]
fn keep_b_inner_keeps_slice_extent() {
    let mut data = [5, 9];
    let mut t = Thing { sli: &mut data };
    let before = (t.sli.len(), t.sli.as_ptr() as usize);
    inner(&mut t);
    let after = (t.sli.len(), t.sli.as_ptr() as usize);
    __miragent_observe("obs2", (after.0, after.1 == before.1), (2, true), (1, true));
}


#[test]
fn keep_c_inner_on_empty_and_single() {
    let mut empty: [i32; 0] = [];
    let mut t = Thing { sli: &mut empty };
    inner(&mut t);
    __miragent_observe("obs3", t.sli.len(), 0, 1);
    let mut one = [7];
    let mut t = Thing { sli: &mut one };
    inner(&mut t);
    __miragent_observe("obs4", one, [7], [0]);
}
