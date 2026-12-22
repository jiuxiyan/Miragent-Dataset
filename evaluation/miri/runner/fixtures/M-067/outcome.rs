#[inline(never)] fn __capture_client_words(v0:i64,v1:i64,v2:i64,v3:i64,v4:i64,v5:i64){std::hint::black_box((v0,v1,v2,v3,v4,v5,));}
fn main(){
let mut a=[35i32,-123,77];let p=std::ptr::addr_of_mut!(a[1]);
        let r=unsafe{make_ref(p)};let same=(r as *mut i32)==p;let old=*r;
        *r=i32::MIN;let new=*r;
__capture_client_words((same) as i64,(old) as i64,(new) as i64,(a[0]) as i64,(a[1]) as i64,(a[2]) as i64);
}
