// Preservation tests for M-374.










#[test]
fn keep_other_receiver_types_dispatch() {
    let flag = true;
    let letter = 'x';
    let triple = [1u16, 2, 3];
    let objects: [&dyn Trait<for<'a> fn(&'a ())>; 3] = [&flag, &letter, &triple];
    let mut completed = 0;
    for object in objects {
        object.foo();
        completed += 1;
    }
    __miragent_observe("obs1", completed, 3, 2);
}


#[test]
fn keep_wide_receiver_repeats_dispatch() {
    let wide = -1i64;
    let object: &dyn Trait<for<'a> fn(&'a ())> = &wide;
    let mut completed = 0;
    for _ in 0..8 {
        object.foo();
        completed += 1;
    }
    __miragent_observe("obs2", completed, 8, 7);
}
