#[inline(never)] fn __capture_client_words(v0:i64,v1:i64,v2:i64,v3:i64){std::hint::black_box((v0,v1,v2,v3,));}
fn main(){
let mut a=173u8;let mut b=69u8;
    let x=std::ptr::addr_of_mut!(a);let y=std::ptr::addr_of_mut!(b);
    let first;let second;
    unsafe{
        P=x;std::mem::drop((HasDrop,1u8));first=P==x;
        P=y;std::mem::drop((HasDrop,2u8));second=P==y;
    }
__capture_client_words((first) as i64,(second) as i64,(a) as i64,(b) as i64);
}
