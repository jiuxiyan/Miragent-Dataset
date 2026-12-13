#![forbid(unsafe_code)]
use b211_harness_022::build_frame;

fn main() {
    let mut frame = build_frame();
    let src = vec![0u8; 16];
    // <[u8]>::as_ptr() is safe and returns a valid pointer to a live allocation.
    let ptrs: Vec<*const u8> = vec![src.as_ptr()];
    let linesizes: Vec<usize> = vec![4];
    frame.copy_from_raw_parts(ptrs.into_iter(), linesizes.into_iter());
    println!("B211_LEGAL_COPY_CLEAN");
}
