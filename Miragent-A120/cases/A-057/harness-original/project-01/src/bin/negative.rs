#![forbid(unsafe_code)]
use b211_harness_022::build_frame;

fn main() {
    let mut frame = build_frame();
    // ptr::null() is a safe const fn; no unsafe block is used anywhere.
    let ptrs: Vec<*const u8> = vec![std::ptr::null()];
    let linesizes: Vec<usize> = vec![4];
    frame.copy_from_raw_parts(ptrs.into_iter(), linesizes.into_iter());
    println!("B211_NO_UB_UNEXPECTED");
}
