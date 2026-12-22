#[inline(never)] fn __capture_client_words(v0:i64,v1:i64,v2:i64,v3:i64){std::hint::black_box((v0,v1,v2,v3,));}
fn main(){
let mut a=[29u8,70,93];let mut b=44u8;
    let pa=a.as_mut_ptr();let pb=std::ptr::addr_of_mut!(b);
    unsafe {deref(pa,pb);deref(pa.add(2),pa.add(1));}
__capture_client_words((a[0]) as i64,(a[1]) as i64,(a[2]) as i64,(b) as i64);
}
