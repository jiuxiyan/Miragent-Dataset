// Preservation tests for M-103.







#[test]
fn keep_boundary_payloads_are_kept() {
    let mut seen = [(false, 0); 4];
    let values = [i32::MIN, -1, 1, i32::MAX];
    for (slot, value) in seen.iter_mut().zip(values) {
        let mut item = Option::Some(std::num::NonZero::new(value).unwrap());
        set_discriminant(&mut item);
        *slot = match item {
            Option::Some(got) => (true, got.get()),
            Option::None => (false, 0),
        };
    }
    __miragent_observe(
        "obs1",
        seen,
        [(true, i32::MIN), (true, -1), (true, 1), (true, i32::MAX)],
        [(false, 0), (false, 0), (false, 0), (false, 0)],
    );
}


#[test]
fn keep_repeated_calls_leave_state_unchanged() {
    let mut item = Option::Some(std::num::NonZero::new(7).unwrap());
    set_discriminant(&mut item);
    set_discriminant(&mut item);
    let after_two = match item {
        Option::Some(got) => got.get(),
        Option::None => 0,
    };
    item = Option::Some(std::num::NonZero::new(5).unwrap());
    set_discriminant(&mut item);
    let after_reassign = match item {
        Option::Some(got) => got.get(),
        Option::None => 0,
    };
    __miragent_observe("obs2", (after_two, after_reassign), (7, 5), (1, 1));
}


#[test]
fn keep_set_after_each_reassignment() {
    let mut item = Option::None;
    let mut read_back = [0; 3];
    for (step, value) in [2, -3, 11].into_iter().enumerate() {
        item = Option::Some(std::num::NonZero::new(value).unwrap());
        set_discriminant(&mut item);
        read_back[step] = match item {
            Option::Some(got) => got.get(),
            Option::None => 0,
        };
    }
    __miragent_observe("obs3", read_back, [2, -3, 11], [3, -2, 12]);
}
