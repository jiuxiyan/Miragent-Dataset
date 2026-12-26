#![feature(portable_simd)]
use std::simd;

fn main() {
    fn f(_: simd::u32x8) {}


    let g;
    g = unsafe { std::mem::transmute::<fn(simd::u32x8), fn(simd::u64x4)>(f) };

    g(Default::default())
}
