



pub fn main() {
    let mut x: u32 = 42;

    let ref_base;
    ref_base = &mut x;

    let int = ref_base as *mut u32 as usize;
    let wild = int as *mut u32;

    let reb = unsafe { &mut *wild };
    let ptr_reb = reb as *mut u32;
    let ref1 = unsafe { &mut *ptr_reb };
    let _int1 = ref1 as *mut u32 as usize;
    let ref2 = unsafe { &mut *ptr_reb };

























    unsafe { *wild = 13 };


    let _succ = *ref1;

    let _fail = *ref2;
}
