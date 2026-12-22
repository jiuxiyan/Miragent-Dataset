#[inline(never)] fn __capture_client_words(v0:i64,v1:i64){std::hint::black_box((v0,v1,));}
fn main(){
fn plus(x:*mut i32){unsafe{*x+=11;}}
    let mut x=Box::new(-23i32); let mut y=91i32;
    inner(&mut *x,plus);inner(&mut y,plus);
    let a=*x;drop(x);
__capture_client_words((a) as i64,(y) as i64);
}
