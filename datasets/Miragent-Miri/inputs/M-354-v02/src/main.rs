


#![allow(invalid_reference_casting)]

fn main() {

    for _ in 0..20 {
        let x;
        x = [2u16, 3, 4];
        let x = &x[0] as *const _ as *const u32;

        let _x = unsafe { &*x };
    }
}
