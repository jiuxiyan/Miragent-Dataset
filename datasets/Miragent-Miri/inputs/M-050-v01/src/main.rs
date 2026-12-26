


#![allow(unreachable_code)]
#![feature(never_type)]

fn main() {
    let p = {
        let initial_value = 42;
        let boxed_value = Box::new(initial_value);
        &*boxed_value as *const i32 as *const !
    };
    unsafe {
        match *p {}
    }
    panic!("this should never print");
}
