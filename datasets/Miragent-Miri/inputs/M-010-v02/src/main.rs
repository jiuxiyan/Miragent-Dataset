



fn retarget(x: &mut &u32, target: &mut u32) {
    unsafe {
        *x = &mut *(target as *mut _);
    }
}

fn main() {
    let mut local_value = 42;
    let target = &mut local_value;
    let mut target_alias = &42;
    retarget(&mut target_alias, target);

    *target = 13;
    let _val = *target_alias;


}
