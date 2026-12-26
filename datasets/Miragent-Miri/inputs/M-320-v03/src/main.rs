








pub fn main() {
    let ref_base = &mut 42u32;

    let int0 = ref_base as *mut u32 as usize;
    let wild = int0 as *mut u32;

    let reb1 = unsafe { &mut *wild };

    let reb2 = unsafe { &mut *wild };

    let ref3 = &mut *reb1;
    let _int3 = ref3 as *mut u32 as usize;

    let fourth_view = &mut *reb2;
    let _int4 = fourth_view as *mut u32 as usize;




























    *fourth_view = 13;


    let _fail = *reb1;
}
