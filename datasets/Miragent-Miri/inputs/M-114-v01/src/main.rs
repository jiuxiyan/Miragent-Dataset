#![feature(portable_simd)]




struct S(
    #[allow(dead_code)] i32,
    #[allow(dead_code)] i32,
    #[allow(dead_code)] i32,
    #[allow(dead_code)] i32,
);
type A = [i32; 4];

fn main() {
    fn f(_: S) {}


    let g;
    g = unsafe { std::mem::transmute::<fn(S), fn(A)>(f) };

    g(Default::default())
}
