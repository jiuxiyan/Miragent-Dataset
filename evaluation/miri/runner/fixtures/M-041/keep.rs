// Preservation tests for M-041.






#[test]
fn keep_a_writes_five_and_returns_five() {
    let mut value = 3;
    let got = foo(&mut value);
    __miragent_observe("obs1", got, 5, 3);
    __miragent_observe("obs2", value, 5, 3);
}


#[test]
fn keep_b_write_reaches_owner_through_reborrow() {
    let mut owner = 21;
    let got = {
        let r = &mut owner;
        foo(r)
    };
    __miragent_observe("obs3", (got, owner), (5, 5), (5, 21));
}


#[test]
fn keep_c_entry_completes_repeatedly() {
    let mut completed = 0;
    for _ in 0..8 {
        let ok = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| { main(); })).is_ok();
        completed += usize::from(ok);
    }
    __miragent_observe("obs4", completed, 8, 7);
}
