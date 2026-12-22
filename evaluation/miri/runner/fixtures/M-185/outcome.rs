#[inline(never)]fn __capture_client_words(a0:i64,a1:i64,a2:i64){std::hint::black_box((a0,a1,a2));}
fn main(){let a=[5i32;260];let mut out=[0usize;3];for (j,x) in [&a[2..2],&a[1..2],&a[3..]].into_iter().enumerate(){let p:*const [i32]=x;out[j]=unsafe{deref_meta(&p)};}__capture_client_words((out[0])as i64,(out[1])as i64,(out[2])as i64);}
