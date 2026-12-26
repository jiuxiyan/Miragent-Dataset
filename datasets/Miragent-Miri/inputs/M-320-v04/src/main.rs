








pub fn main() {
    let mut x: u32 = 42;

    let ref_base = &mut x;

    let int0 = ref_base as *mut u32 as usize;
    let wild = int0 as *mut u32;

    let first_reborrow = unsafe { &mut *wild };

    let second_reborrow = unsafe { &mut *wild };

    let third_view = &mut *first_reborrow;
    let _int3 = third_view as *mut u32 as usize;

    let ref4 = &mut *second_reborrow;
    let _int4 = ref4 as *mut u32 as usize;




























    *ref4 = 13;


    let _fail = *first_reborrow;
}
