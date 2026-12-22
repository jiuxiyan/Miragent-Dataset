#[inline(never)]fn r27_capture(v0:i64,v1:i64,v2:i64,v3:i64){std::hint::black_box((v0,v1,v2,v3));}

static R27_COUNT:std::sync::atomic::AtomicUsize=std::sync::atomic::AtomicUsize::new(0);
static R27_MATCH:std::sync::atomic::AtomicUsize=std::sync::atomic::AtomicUsize::new(0);
static R27_SLOT:std::sync::atomic::AtomicUsize=std::sync::atomic::AtomicUsize::new(0);
fn r27_callback(address:usize){
    use std::sync::atomic::Ordering::SeqCst;
    R27_COUNT.fetch_add(1,SeqCst);
    R27_MATCH.fetch_add(usize::from(R27_SLOT.load(SeqCst)==address),SeqCst);
}
fn main(){
    use std::sync::atomic::Ordering::SeqCst;
    let mut a=[1i32,i32::MIN,2];
    let mut b=Box::new(i32::MAX);
    R27_SLOT.store(&a[1] as *const i32 as usize, SeqCst);
    inner(&mut a[1],r27_callback);
    R27_SLOT.store(&*b as *const i32 as usize, SeqCst);
    inner(&mut b,r27_callback);
    r27_capture((R27_COUNT.load(SeqCst))as i64,(R27_MATCH.load(SeqCst))as i64,(a[1])as i64,(*b)as i64);
}
