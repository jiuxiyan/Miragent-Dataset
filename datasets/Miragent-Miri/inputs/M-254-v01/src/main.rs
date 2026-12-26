




struct Thing<'a> {
    sli: &'a mut [i32],
}

fn main() {
    let mut t = Thing { sli: &mut [0, 1, 2] };
    let ptr;
    ptr = t.sli.as_ptr();
    inner(&mut t);
    unsafe {
        let _oof = *ptr;
    }
}

fn inner(t: &mut Thing) {
    let _ = t.sli.as_mut_ptr();
}
