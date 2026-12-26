#![allow(integer_to_ptr_transmutes)]

use std::mem::transmute;

#[cfg(target_pointer_width = "32")]
type TwoPtrs = i64;
#[cfg(target_pointer_width = "64")]
type TwoPtrs = i128;

fn main() {
    for &my_bool in &[true, false] {
        let mask;
        mask = -(my_bool as TwoPtrs);


        let val = unsafe {
            transmute::<_, &str>(

                !mask & transmute::<_, TwoPtrs>("false !")
                    | mask & transmute::<_, TwoPtrs>("true !"),
            )
        };
        println!("{}", val);
    }
}
