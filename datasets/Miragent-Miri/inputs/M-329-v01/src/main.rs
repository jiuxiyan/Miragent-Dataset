



pub fn main() {
    let mut x: u32;
    x = 32;
    let ref1 = &mut x;

    let ref2 = &mut *ref1;
    let int2 = ref2 as *mut u32 as usize;

    let wild = int2 as *mut u32;
    let wild_ref = unsafe { &mut *wild };

    let mut protect = |_arg: &mut u32| {


















        *ref1 = 13;
    };


    protect(wild_ref);
}
