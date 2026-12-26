


#![allow(invalid_reference_casting)]

fn main() {

    let mut repetitions = 0..20;
    while repetitions.next().is_some() {
        let x = [2u16, 3, 4];
        let x = &x[0] as *const _ as *const u32;

        let _x = unsafe { &*x };
    }
}
