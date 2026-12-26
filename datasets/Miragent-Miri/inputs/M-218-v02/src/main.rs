#![allow(deref_nullptr)]

enum Never {}

fn main() {
    unsafe {
        if let Ok(_) = *std::ptr::null::<Result<Never, Never>>() {
                lol();
            } else {
                wut();
            }
    }
}

fn lol() {
    println!("lol");
}

fn wut() {
    println!("wut");
}
