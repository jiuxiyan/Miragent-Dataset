#[inline(never)]fn r27_capture(v0:i64,v1:i64,v2:i64,v3:i64){std::hint::black_box((v0,v1,v2,v3));}

fn main(){
    use std::sync::atomic::Ordering::Relaxed;
    let x:&'static std::sync::atomic::AtomicUsize=static_uninit_atomic();
    let before=x.load(Relaxed);
    x.store(usize::MAX,Relaxed);
    let a=x.load(Relaxed);
    x.store(1usize<<63,Relaxed);
    let b=x.load(Relaxed);
    x.store(0,Relaxed);
    let c=x.load(Relaxed);
    r27_capture((before)as i64,(a)as i64,(b)as i64,(c)as i64);
}
