








pub fn main() {
    let mut x: u32;
    x = 42;

    let base_reference = &mut x;

    let int0 = base_reference as *mut u32 as usize;
    let wild = int0 as *mut u32;

    let reb1 = unsafe { &mut *wild };

    let reb2 = unsafe { &mut *wild };

    let ref3 = &mut *reb1;
    let _int3 = ref3 as *mut u32 as usize;

    let ref4 = &mut *reb2;
    let _int4 = ref4 as *mut u32 as usize;




























    *ref4 = 13;


    let _fail = *reb1;
}
