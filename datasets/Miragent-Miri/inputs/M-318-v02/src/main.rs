




pub fn main() {
    let mut local_value: u32 = 42;

    let ref_base = &mut local_value;

    let int0 = ref_base as *mut u32 as usize;
    let wild = int0 as *mut u32;

    let reb1 = unsafe { &mut *wild };

    let reb2 = unsafe { &mut *wild };

    let ref3 = &mut *reb2;
    let _int3 = ref3 as *mut u32 as usize;
























    *ref3 = 13;

    let _fail = *reb1;
}
