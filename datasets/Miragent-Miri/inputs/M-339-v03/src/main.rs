



pub fn main() {
    let mut x: u32 = 42;

    let ref_base = &mut x;

    let int = ref_base as *mut u32 as usize;
    let wild = int as *mut u32;

    let reb = unsafe { &mut *wild };
    let ptr_reb = reb as *mut u32;
    let first_view = unsafe { &mut *ptr_reb };
    let _int1 = first_view as *mut u32 as usize;
    let ref2 = unsafe { &mut *ptr_reb };

























    unsafe { *wild = 13 };


    let _succ = *first_view;

    let _fail = *ref2;
}
