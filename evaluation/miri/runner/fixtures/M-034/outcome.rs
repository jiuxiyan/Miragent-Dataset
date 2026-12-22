#[inline(never)] fn __capture_client_words(v0:i64,v1:i64,v2:i64,v3:i64){std::hint::black_box((v0,v1,v2,v3,));}
fn main(){
let mut x=-93i32;let mut y=i32::MAX;let log=std::cell::Cell::new(0i32);
        dealloc_while_running(Newtype(&mut x, i32::MAX),||log.set(log.get()*10+3));
        let first=log.get();
        dealloc_while_running(Newtype(&mut y, i32::MIN),||log.set(log.get()*10+8));
__capture_client_words((first) as i64,(log.get()) as i64,(x) as i64,(y) as i64);
}
