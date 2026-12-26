#![allow(dead_code)]


#[repr(C, packed)]
struct Data {
    pad: u8,
    ptr: &'static i32,
}


struct Wrapper {
    align: u64,
    data: Data,
}

static G: i32 = 0;

fn main() {
    let mut w = Wrapper { align: 0, data: Data { pad: 0, ptr: &G } };





    let d_alias;
    d_alias = &mut w.data as *mut _ as *mut *const u8;
    unsafe {
        let x = *d_alias;
        let _val = *x;
    }
}
