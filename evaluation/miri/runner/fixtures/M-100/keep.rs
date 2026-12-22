// Preservation tests for M-100.








#[test]
fn keep_boundary_payloads_dispatch() {
    let mut completed = 0;
    for x in [i32::MIN, i32::MIN + 1, -1, 0, 1, i32::MAX - 1, i32::MAX] {
        let obj: Box<dyn T1> = Box::new(x);
        let ok = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| obj.method1())).is_ok();
        completed += usize::from(ok);
    }
    __miragent_observe("obs1", completed, 7, 6);
}


#[test]
fn keep_dense_payload_range_dispatch() {
    let mut completed = 0;
    for x in -256..256 {
        let obj: Box<dyn T1> = Box::new(x);
        let ok = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| obj.method1())).is_ok();
        completed += usize::from(ok);
    }
    __miragent_observe("obs2", completed, 512, 511);
}
