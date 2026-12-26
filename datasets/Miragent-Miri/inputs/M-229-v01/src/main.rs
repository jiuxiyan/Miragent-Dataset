


#![feature(never_type)]

struct Human;

fn main() {
    let _optional_person = (core::mem::size_of::<Human>(), core::mem::size_of::<Option<Human>>());

    let _x: ! = unsafe {
        std::mem::transmute::<Human, !>(Human)
    };
}
