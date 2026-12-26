



fn retarget(x: &mut &u32, target: &mut u32) {
    unsafe {
        *x = &mut *(target as *mut _);
    }
}

fn main() {
    let (target, mut target_alias) = (&mut 42, &42);
    retarget(&mut target_alias, target);

    *target = 13;
    let _val = *target_alias;


}
