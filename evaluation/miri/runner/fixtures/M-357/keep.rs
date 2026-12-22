// Preservation tests for M-357.




#[test]
fn keep_byte_view_carries_payload() {
    let mut bytes = [0u8; 8];
    bytes[0..2].copy_from_slice(&7u16.to_ne_bytes());
    bytes[4..8].copy_from_slice(&9u32.to_ne_bytes());
    let u = FooBar { bar: Bar { bytes } };
    let f: Foo = unsafe { u.foo };
    __miragent_observe("obs1", (f.val16, f.val32), (7, 9), (9, 7));
}


#[test]
fn keep_entry_completes_repeatedly() {
    let mut completed = 0;
    for _ in 0..8 {
        let ok = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| { main(); })).is_ok();
        completed += usize::from(ok);
    }
    __miragent_observe("obs2", completed, 8, 7);
}


#[test]
fn keep_type_layout() {
    __miragent_observe(
        "obs3",
        (std::mem::offset_of!(Foo, val16), std::mem::offset_of!(Foo, val32)),
        (0, 4),
        (4, 0),
    );
    __miragent_observe("obs4", (std::mem::size_of::<Bar>(), std::mem::align_of::<Bar>()), (8, 1), (8, 4));
}
