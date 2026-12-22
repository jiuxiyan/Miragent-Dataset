#[inline(never)] fn __capture_client_words(v0:i64,v1:i64,v2:i64,v3:i64,v4:i64){std::hint::black_box((v0,v1,v2,v3,v4,));}
fn main(){
let mut buf=[21u8,48,201,2,71];
    for idx in [1usize,3] {
        P.store(std::ptr::null_mut(),std::sync::atomic::Ordering::Relaxed);
        let p=std::ptr::addr_of_mut!(buf[idx]); let t=spawn_thread(); finish(t,p);
    }
__capture_client_words((buf[0]) as i64,(buf[1]) as i64,(buf[2]) as i64,(buf[3]) as i64,(buf[4]) as i64);
}
