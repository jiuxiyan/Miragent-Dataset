#![forbid(unsafe_code)]
// B199 safe public-API probe. Fixed 0.26.2 rejects malformed dimensions by
// panic before filter reaches the unchecked getter; catch_unwind makes that
// documented safe rejection return rc0 while Miri still reports UB on 0.26.1.
use std::panic::{catch_unwind, AssertUnwindSafe};

use imageproc::filter::filter;
use imageproc::image::{GrayImage, Luma};
use imageproc::kernel::Kernel;

fn main() {
    let outcome = catch_unwind(AssertUnwindSafe(|| {
        let kernel_data: &[u8] = &[];
        let kernel = Kernel::new(kernel_data, 1 << 16, 1 << 16);
        let image = GrayImage::from_pixel(1, 1, Luma([1u8]));
        let filtered: GrayImage = filter(&image, kernel, |value| value);
        filtered
    }));
    match outcome {
        Ok(_) => println!("B199_NEGATIVE_INPUT_NOT_REJECTED"),
        Err(_) => println!("B199_SAFE_PANIC_REJECTION_RC0"),
    }
}
