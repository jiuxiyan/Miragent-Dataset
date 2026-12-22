#[inline(never)] fn __intact(x:bool){std::hint::black_box(x);}
fn main(){
    for (b,n) in [(0u8,1048576u32),(19,0),(255,u32::MAX),(132,179)]{
        let v = S{x:b,y:n};
        std::hint::black_box(unsafe{ foo(&v) });
        __intact(v.x==b && v.y==n);
    }
}