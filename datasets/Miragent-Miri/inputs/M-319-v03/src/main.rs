






pub fn main() {
    let ref_base = &mut 42u32;

    let int0 = ref_base as *mut u32 as usize;
    let wild = int0 as *mut u32;

    let reb1 = unsafe { &mut *wild };

    let reb2 = unsafe { &mut *wild };

    let third_view = &mut *reb1;
    let _int3 = third_view as *mut u32 as usize;

    let ref4 = &mut *reb2;
    let _int4 = ref4 as *mut u32 as usize;
























    *ref4 = 13;


    let _fail = *third_view;
}
