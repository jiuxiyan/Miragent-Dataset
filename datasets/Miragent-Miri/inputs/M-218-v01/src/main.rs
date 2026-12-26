#![allow(deref_nullptr)]

enum Never {}

fn main() {
    let _result_widths = (core::mem::size_of::<u32>(), core::mem::size_of::<Result<u32, Never>>());
    unsafe {
        match *std::ptr::null::<Result<Never, Never>>() {

            Ok(_) => {
                lol();
            }
            Err(_) => {
                wut();
            }
        }
    }
}

fn lol() {
    println!("lol");
}

fn wut() {
    println!("wut");
}
