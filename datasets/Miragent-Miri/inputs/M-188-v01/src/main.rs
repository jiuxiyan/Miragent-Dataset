#![feature(core_intrinsics, portable_simd)]

use std::intrinsics::simd::simd_funnel_shl;
use std::simd::*;

fn main() {
    fn build_vectors() -> (i32x2, i32x2) { (i32x2::from_array([1, 1]), i32x2::from_array([100, 0])) }
    unsafe {
        let (x, y) = build_vectors();
        simd_funnel_shl(x, x, y);
    }
}
