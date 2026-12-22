// Preservation tests for M-068.






#[test]
fn keep_evil_keeps_value_and_registration() {
    let mut x = i32::MIN;
    fill(&mut x);
    let address = &mut x as *mut i32 as usize;
    evil();
    __miragent_observe("obs1", (x, unsafe { LEAK } == address), (i32::MIN, true), (0, true));
    evil();
    __miragent_observe("obs2", (x, unsafe { LEAK } == address), (i32::MIN, true), (i32::MIN, false));
}


#[test]
fn keep_latest_registration_survives_evil() {
    let (mut a, mut b) = (i32::MAX, -7);
    fill(&mut a);
    fill(&mut b);
    let address = &mut b as *mut i32 as usize;
    evil();
    __miragent_observe("obs3", (a, b, unsafe { LEAK } == address), (i32::MAX, -7, true), (i32::MAX, 0, true));
}
