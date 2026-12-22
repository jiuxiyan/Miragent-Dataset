#[inline(never)] fn __capture_client_words(v0:i64,v1:i64,v2:i64,v3:i64){std::hint::black_box((v0,v1,v2,v3,));}
fn main(){
let mut a=[44u8,171,19];let mut b=81u8;
    fun1(&mut a[1]);fun2();fun1(&mut b);fun2();fun2();
__capture_client_words((a[0]) as i64,(a[1]) as i64,(a[2]) as i64,(b) as i64);
}
