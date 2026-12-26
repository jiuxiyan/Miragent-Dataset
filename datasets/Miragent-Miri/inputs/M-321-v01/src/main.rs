



pub fn main() {
    use std::alloc::Layout;
    let x = unsafe { std::alloc::alloc_zeroed(Layout::new::<u32>()) as *mut u32 };

    let ref1 = unsafe { &mut *x };
    let second_ref = unsafe { &mut *x };

    let int = ref1 as *mut u32 as usize;
    let wild = int as *mut u32;

    *second_ref = 14;




    unsafe { std::alloc::dealloc(wild as *mut u8, Layout::new::<u32>()) };
}
