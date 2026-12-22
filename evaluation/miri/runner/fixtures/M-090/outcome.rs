#[inline(never)] fn __capture_client_words(v0:i64,v1:i64,v2:i64,v3:i64,v4:i64,v5:i64,v6:i64,v7:i64){std::hint::black_box((v0,v1,v2,v3,v4,v5,v6,v7,));}
fn main(){
let x=std::sync::atomic::AtomicU16::new(0x731d);
    let view=convert(&x); let ord=std::sync::atomic::Ordering::SeqCst;
    let same=view.as_ptr().cast::<u8>()==std::ptr::from_ref(&x).cast::<u8>();
    let low=view[0].load(ord); let high=view[1].load(ord);
    view[0].store(99,ord); let first=x.load(ord);
    x.store(0xf102,ord); let lo=view[0].load(ord); let hi=view[1].load(ord);
    view[1].store(7,ord); let end=x.load(ord);
__capture_client_words((same) as i64,(view.len()) as i64,(low) as i64,(high) as i64,(first) as i64,(lo) as i64,(hi) as i64,(end) as i64);
}
