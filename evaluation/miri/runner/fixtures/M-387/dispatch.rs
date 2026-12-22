#[inline(never)]fn r27_capture(v0:i64,v1:i64,v2:i64,v3:i64){std::hint::black_box((v0,v1,v2,v3));}

static R27_RESULT:std::sync::atomic::AtomicUsize=std::sync::atomic::AtomicUsize::new(0);
fn r27_first(){R27_RESULT.store(29,std::sync::atomic::Ordering::SeqCst);}
fn r27_second(){R27_RESULT.store(89,std::sync::atomic::Ordering::SeqCst);}
fn main(){
    let mut slot=MyUninit{init:()};
    slot.uninit=[r27_first];
    let first=unsafe{slot.uninit};
    first[0]();
    let a=R27_RESULT.load(std::sync::atomic::Ordering::SeqCst);
    slot.uninit=[r27_second];
    let second=unsafe{slot.uninit};
    second[0]();
    let b=R27_RESULT.load(std::sync::atomic::Ordering::SeqCst);
    r27_capture((a)as i64,(b)as i64,(std::mem::size_of::<MyUninit>())as i64,(std::mem::align_of::<MyUninit>())as i64);
}
