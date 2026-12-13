#![forbid(unsafe_code)]
// B199 legal semantic control using only safe public imageproc APIs.
use imageproc::filter::filter;
use imageproc::image::{GrayImage, Luma};
use imageproc::kernel::Kernel;

fn main() {
    let kernel_data: &[u8] = &[0, 0, 0, 0, 1, 0, 0, 0, 0];
    let kernel = Kernel::new(kernel_data, 3, 3);
    let image = GrayImage::from_pixel(1, 1, Luma([7u8]));
    let filtered: GrayImage = filter(&image, kernel, |value| value);
    assert_eq!(filtered.get_pixel(0, 0)[0], 7);
    println!("B199_LEGAL_3X3_FILTER_OK");
}
