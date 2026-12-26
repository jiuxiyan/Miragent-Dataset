use std::mem;

#[repr(C)]
struct Pair(u8, u16);

fn main() {
    let _pair_padding = core::mem::size_of::<Pair>() - core::mem::size_of::<u8>() - core::mem::size_of::<u16>();
    unsafe {
        let p: Pair = mem::transmute(0u32);
        let c = &p as *const _ as *const u8;

        let _val = *c.add(1);

    }
}
