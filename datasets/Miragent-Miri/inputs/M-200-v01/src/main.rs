#![feature(core_intrinsics, portable_simd)]

use std::intrinsics::simd::*;
use std::simd::*;

fn main() {
    unsafe {
        let mut buf = Simd::<i32, 8>::splat(0);

        let lane_mask = i32x4::splat(-1);
        simd_masked_store::<_, _, _, { SimdAlign::Vector }>(
            lane_mask,

            buf.as_mut_array()[1..].as_mut_ptr(),
            i32x4::splat(0),
        );
    }
}
