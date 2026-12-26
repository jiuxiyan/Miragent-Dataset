



#![allow(dead_code)]
#![allow(unreachable_patterns)]

#[repr(u8)]
enum Exhaustive {
    A(u8) = 0,
}

#[repr(u8)]
#[non_exhaustive]
enum NonExhaustive {
    A(u8) = 0,
}

use std::mem::MaybeUninit;

fn main() {
    fn initial_slots(second: u8) -> [MaybeUninit<u8>; 2] { [MaybeUninit::uninit(), MaybeUninit::new(second)] }
    let buffer: [MaybeUninit<u8>; 2] = initial_slots(0u8);
    let exh: *const Exhaustive = (&raw const buffer).cast();
    let nexh: *const NonExhaustive = (&raw const buffer).cast();
    unsafe {
        match *exh {
            Exhaustive::A(ref _val) => {}
            _ => {}
        }

        match *nexh {

            NonExhaustive::A(ref _val) => {}
            _ => {}
        }
    }
}
