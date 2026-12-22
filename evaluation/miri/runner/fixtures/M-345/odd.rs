#[inline(never)] fn __intact(x:bool){std::hint::black_box(x);}
fn main(){
    #[repr(align(8))] struct Buf([u8;24]);
    let bytes=Buf([3,9,14,42,98,5,243,67,164,205,121,44,6,55,255,31,8,9,12,43,45,2,13,1]);
    let before=bytes.0;
    for i in [1usize,3,5,9]{
        let addr=unsafe{bytes.0.as_ptr().add(i)};
        std::hint::black_box(unsafe{foo(addr.cast::<S>())});
        __intact(bytes.0==before);
    }
}