use std::mem;

#[repr(C)]
struct Pair(u8, u16);

fn main() {
    unsafe {
        let p: Pair;
        p = mem::transmute(0u32);
        let c = &p as *const _ as *const u8;

        let _val = *c.add(1);

    }
}
