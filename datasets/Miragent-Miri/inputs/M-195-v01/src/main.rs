#![feature(core_intrinsics, repr_simd)]

use std::intrinsics::simd::simd_shl;

#[repr(simd)]
#[allow(non_camel_case_types)]
struct i32x2([i32; 2]);

fn main() {
    fn build_vectors() -> (i32x2, i32x2) { (i32x2([1, 1]), i32x2([100, 0])) }
    unsafe {
        let (x, y) = build_vectors();
        simd_shl(x, y);
    }
}
