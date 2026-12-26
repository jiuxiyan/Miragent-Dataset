



pub fn main() {
    let mut x: u32;
    x = 42;

    let ptr_base = &mut x as *mut u32;
    let ref1 = unsafe { &mut *ptr_base };
    let ref2 = unsafe { &mut *ptr_base };

    let protect = |arg: &mut u32| {

        let int = arg as *mut u32 as usize;
        let wild = int as *mut u32;



        let _x = *ref2;


        unsafe { *wild = 4 };
    };

    protect(ref1);
}
