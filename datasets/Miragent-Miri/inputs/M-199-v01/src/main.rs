#![feature(core_intrinsics, portable_simd)]

use std::intrinsics::simd::*;
use std::simd::*;

fn main() {
    unsafe {
        let mut buf = [0u32; 5];

        let lane_mask = i32x4::splat(-1);
        simd_masked_store::<_, _, _, { SimdAlign::Element }>(
            lane_mask,

            buf.as_mut_ptr().byte_offset(1),
            i32x4::splat(0),
        );
    }
}
