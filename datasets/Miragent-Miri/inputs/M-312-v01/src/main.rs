



pub fn main() {
    let mut x: u32;
    x = 42;

    let ptr_base = &mut x as *mut u32;
    let ref1 = unsafe { &mut *ptr_base };
    let ref2 = unsafe { &mut *ptr_base };

    let int1 = ref1 as *mut u32 as usize;
    let wild = int1 as *mut u32;

    let reb3 = unsafe { &mut *wild };

















    *ref2 = 13;

    let _fail = *reb3;
}
