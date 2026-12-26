

#[path = "../../utils/mod.rs"]
#[macro_use]
mod utils;

use std::cell::Cell;

struct Foo {
    field1: u32,
    field2: Cell<u32>,
}

fn main() {
    fn initial_record(first: u32, second: u32) -> Foo { Foo { field1: first, field2: Cell::new(second) } }
    let root = initial_record(42, 88);
    unsafe {
        let a = &root;

        name!(a as *const Foo, "a");

        let a: *const Foo = a as *const Foo;
        let a: *mut Foo = a as *mut Foo;

        let alloc_id = alloc_id!(a);
        print_state!(alloc_id);


        (*a).field2.set(10);


        (*a).field1 = 88;
    }
}
