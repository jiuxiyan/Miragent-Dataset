// Preservation tests for M-239.









#[test]
fn keep_a_distinct_writable_pointers_untouched() {
    let mut a = 3u8;
    let mut b = 5u8;
    let mut buf = [7u8, 11, 13];
    let pa: *mut u8 = &mut a;
    let pb: *mut u8 = &mut b;
    let base: *mut u8 = buf.as_mut_ptr();
    let mut done = 0;
    unsafe {
        deref(pa, pb);
        done += 1;
        deref(base.add(1), base);
        done += 1;
        deref(base, base.add(2));
        done += 1;
        deref(pb, base.add(1));
        done += 1;
    }
    __miragent_observe(
        "obs1",
        (done, a, b, buf),
        (4, 3, 5, [7, 11, 13]),
        (4, 0, 5, [7, 11, 13]),
    );
}


#[test]
fn keep_b_distinct_unreadable_left_not_touched() {
    let mut buf = [2u8, 3, 5];
    let base: *mut u8 = buf.as_mut_ptr();
    let mut done = 0;
    unsafe {
        let end: *const u8 = buf.as_ptr().add(3);
        deref(std::ptr::null(), base);
        done += 1;
        deref(end, base.add(1));
        done += 1;
        deref(std::ptr::null(), base.add(2));
        done += 1;
    }
    __miragent_observe("obs2", (done, buf), (3, [2, 3, 5]), (2, [2, 3, 5]));
}
