use std::mem::transmute;

enum Void {}

fn main() {
    let _record_drop = (core::mem::needs_drop::<Void>(), core::mem::needs_drop::<(i32, Void)>());

    unsafe {
        let _x: &(i32, Void) = transmute(&42);
    }
}
