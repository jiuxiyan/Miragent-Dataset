use std::mem;

#[allow(unused)]
#[repr(C)]
union U {
    field: (u8, u16),
}

fn main() {
    unsafe {
        let p: U;
        p = mem::transmute(0u32);
        let c = &p as *const _ as *const [u8; 4];

        let _val = *c;

    }
}
