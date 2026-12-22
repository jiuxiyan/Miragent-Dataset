#[test] fn repaired_entry_completes() { main(); }
#[test] fn reports_valid_slice_lengths() {
    let data=[10i32,20,30,40,50]; for len in 0..=data.len() {
        let slice_ptr:*const [i32]=&data[..len]; assert_eq!(unsafe{deref_meta(&slice_ptr)},len);
    }
}
#[test] fn length_is_independent_of_contents() {
    let a=[0i32;3]; let b=[255i32;3]; let pa:*const [i32]=&a; let pb:*const [i32]=&b;
    assert_eq!(unsafe{deref_meta(&pa)},3); assert_eq!(unsafe{deref_meta(&pb)},3);
}
