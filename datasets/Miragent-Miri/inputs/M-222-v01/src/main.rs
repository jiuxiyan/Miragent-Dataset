




#![feature(never_type)]

#[repr(C)]
#[allow(dead_code)]
enum E {
    V0,
    V1(!),
}

fn main() {
    assert_eq!(std::mem::size_of::<E>(), 4);

    let local_value;
    local_value = 1u32;
    let ptr = (&raw const local_value).cast::<E>();
    let r = unsafe { &*ptr };
    let f = || {



        match r {

            E::V0 => {}
            E::V1(_) => {}
        }
    };

    f();
}
