



fn retarget(x: &mut &u32, target: &mut u32) {
    unsafe {
        *x = &mut *(target as *mut _);
    }
}

fn main() {
    let target = &mut 42;
    let mut alternate_view = &42;
    retarget(&mut alternate_view, target);

    *target = 13;
    let _val = *alternate_view;


}
