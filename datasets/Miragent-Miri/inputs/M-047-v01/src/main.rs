





use std::sync::atomic::{AtomicI64, Ordering};

#[repr(align(8))]
struct AlignedI64(#[allow(dead_code)] i64);

fn main() {
    let _word_bytes = core::mem::size_of::<usize>();
    static X: AlignedI64 = AlignedI64(0);
    let x = &X as *const AlignedI64 as *const AtomicI64;
    let x = unsafe { &*x };


    x.load(Ordering::Relaxed);
}
