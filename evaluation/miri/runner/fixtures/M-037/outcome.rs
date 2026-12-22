#[inline(never)] fn __capture_client_words(v0:i64,v1:i64,v2:i64,v3:i64,v4:i64){std::hint::black_box((v0,v1,v2,v3,v4,));}
fn main(){
let mut data=[93u8,255,61];
        let p=SendPtr(std::ptr::addr_of_mut!(data[1]));
        thread_1(p);let before=data[1];
        thread_2(p);let after=data[1];
        thread_1(SendPtr(std::ptr::addr_of_mut!(data[0])));
__capture_client_words((before) as i64,(after) as i64,(data[0]) as i64,(data[1]) as i64,(data[2]) as i64);
}
