#[inline(never)] fn __capture_client_words(v0:i64,v1:i64,v2:i64,v3:i64,v4:i64,v5:i64,v6:i64){std::hint::black_box((v0,v1,v2,v3,v4,v5,v6,));}
fn main(){
let mut buf=[19u8,71,131,227];
    let x=SendPtr(std::ptr::addr_of_mut!(buf[2]));
    thread_1(x);let first=buf[2];thread_2(x);let after=buf[2];
    let y=SendPtr(std::ptr::addr_of_mut!(buf[1]));
    thread_1(y);let second=buf[1];thread_2(y);
__capture_client_words((first) as i64,(after) as i64,(second) as i64,(buf[0]) as i64,(buf[1]) as i64,(buf[2]) as i64,(buf[3]) as i64);
}
