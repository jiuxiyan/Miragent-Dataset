



pub fn main() {
    let mut x: u32 = 32;
    let ref1 = &mut x;

    let second_view = &mut *ref1;
    let second_address = second_view as *mut u32 as usize;

    let wild = second_address as *mut u32;
    let derived_reference = unsafe { &mut *wild };

    let mut protect = |_arg: &mut u32| {


















        *ref1 = 13;
    };


    protect(derived_reference);
}
