



pub fn main() {
    let mut x: u32;
    x = 42;

    let base_reference = &mut x;

    let int1 = base_reference as *mut u32 as usize;
    let wild = int1 as *mut u32;

    let reb = unsafe { &mut *wild };
    let ptr_reb = reb as *mut u32;
    let ref1 = unsafe { &mut *ptr_reb };
    let ref2 = unsafe { &mut *ptr_reb };
























    *ref1 = 13;

    let _fail = *ref2;
}
