// Preservation tests for M-380.








#[test]
fn keep_accepts_scalar_value_boundaries() {
    let mut completed = 0;
    for value in ['\u{D7FF}', '\u{E000}', '\u{FFFD}', '\u{10000}'] {
        let ok = std::panic::catch_unwind(|| switch_int(&value)).is_ok();
        completed += usize::from(ok);
    }
    __miragent_observe("obs1", completed, 4, 3);
}



#[test]
fn keep_takes_explicit_raw_pointers() {
    let a = '\u{7F}';
    let b = '\u{80}';
    let pa: *const char = &a;
    let pb: *const char = std::ptr::from_ref(&b);
    switch_int(pa);
    switch_int(pb);
    __miragent_observe("obs2", (a as u32, b as u32), (0x7F, 0x80), (0xFFFD, 0x80));
}
