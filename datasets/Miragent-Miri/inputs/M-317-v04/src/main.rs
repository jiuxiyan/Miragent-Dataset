




pub fn main() {
    let mut x: u32 = 42;

    let ref_base = &mut x;

    let int0 = ref_base as *mut u32 as usize;
    let wild = int0 as *mut u32;

    let first_reborrow = unsafe { &mut *wild };

    let second_reborrow = unsafe { &mut *wild };
    let _int2 = second_reborrow as *mut u32 as usize;

    let ref3 = &mut *first_reborrow;
    let _int3 = ref3 as *mut u32 as usize;
























    *ref3 = 13;

    let _fail = *second_reborrow;
}
