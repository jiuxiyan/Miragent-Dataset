

#![feature(never_type)]

#[repr(C)]
#[allow(dead_code)]
enum E {
    V0,
    V1,
    V2(!),
}

fn main() {
    assert_eq!(std::mem::size_of::<E>(), 4);

    let val = 2u32;
    let ptr;
    ptr = (&raw const val).cast::<E>();
    let r = unsafe { &*ptr };
    let f = || {



        match r {

            E::V0 => {}
            E::V1 => {}
            E::V2(_) => {}
        }
    };

    f();
}
