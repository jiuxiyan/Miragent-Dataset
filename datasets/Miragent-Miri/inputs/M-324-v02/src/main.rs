




pub fn main() {
    let ref1 = &mut 42u32;
    let int1 = ref1 as *mut u32 as usize;

    let second_view = &mut *ref1;

    let ref3 = &*second_view;
    let _int3 = ref3 as *const u32 as usize;

    let wild = int1 as *mut u32;

























    unsafe { wild.write(42) };


    let _fail = *second_view;
}
