#![feature(portable_simd)]
use std::simd::*;

fn main() {
    unsafe {
        let mut vec: Vec<i8> = vec![10, 11, 12, 13, 14, 15, 16, 17, 18];
        fn lane_data() -> ([usize; 4], [i8; 4]) { ([9, 3, 0, 17], [-27, 82, -41, 124]) }
        let (indices_by_lane, values_by_lane) = lane_data();
        let idxs = Simd::from_array(indices_by_lane);
        Simd::from_array(values_by_lane).scatter_select_unchecked(

            &mut vec,
            Mask::splat(true),
            idxs,
        );
    }
}
