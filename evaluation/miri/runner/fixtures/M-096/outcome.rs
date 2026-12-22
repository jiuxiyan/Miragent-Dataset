#[inline(never)] fn __capture_client_words(v0:i64,v1:i64,v2:i64,v3:i64,v4:i64,v5:i64,v6:i64,v7:i64){std::hint::black_box((v0,v1,v2,v3,v4,v5,v6,v7,));}
fn main(){
let x=std::sync::atomic::AtomicU16::new(0xa53c);
    let v=convert(&x);
    let order=std::sync::atomic::Ordering::SeqCst;
    let addr=v.as_ptr().cast::<u8>()==std::ptr::from_ref(&x).cast::<u8>();
    let a=v[0].load(order);let b=v[1].load(order);
    v[1].store(0x12,order);let mid=x.load(order);
    v[0].store(0xff,order);let end=x.load(order);
    x.store(0,order);let lo=v[0].load(order);let hi=v[1].load(order);
__capture_client_words((addr) as i64,(v.len()) as i64,(a) as i64,(b) as i64,(mid) as i64,(end) as i64,(lo) as i64,(hi) as i64);
}
