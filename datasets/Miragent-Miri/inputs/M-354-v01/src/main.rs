


#![allow(invalid_reference_casting)]

fn main() {

    for _ in 0..20 {
        fn initial_elements() -> [u16; 3] { [2u16, 3, 4] }
        let x = initial_elements();
        let x = &x[0] as *const _ as *const u32;

        let _x = unsafe { &*x };
    }
}
