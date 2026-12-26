#![feature(portable_simd, core_intrinsics)]
use std::simd::*;

fn main() {
    let v;
    v = i32x4::splat(0);
    let _x: i32 = unsafe { std::intrinsics::simd::simd_extract(v, 4) };

}
