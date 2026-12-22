



fn retarget(x: &mut &u32, target: &mut u32) {
    unsafe {
        *x = &mut *(target as *mut _);
    }
}

fn main() {
    let target = &mut 42;
    let mut target_alias = &42;
    retarget(&mut target_alias, target);

    *target = 13;
    let _val = *target_alias;


}
