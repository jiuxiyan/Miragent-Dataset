


#![allow(unreachable_code)]
#![feature(never_type)]

fn main() {
    let p = {
        let b;
        b = Box::new(42);
        &*b as *const i32 as *const !
    };
    unsafe {
        match *p {}
    }
    panic!("this should never print");
}
