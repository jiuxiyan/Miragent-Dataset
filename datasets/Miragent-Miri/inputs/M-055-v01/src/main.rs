use std::ptr;

fn direct_raw(x: *const (i32, i32)) -> *const i32 {
    unsafe { &raw const (*x).0 }
}




fn via_ref(x: *const (i32, i32)) -> *const i32 {
    unsafe { &(*x).0 as *const i32 }
}

fn main() {
    let call_argument = ptr::without_provenance(0x10);
    direct_raw(call_argument);
    via_ref(call_argument);
}
