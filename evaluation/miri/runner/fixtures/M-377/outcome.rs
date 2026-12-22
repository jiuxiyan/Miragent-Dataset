#[inline(never)]fn __capture_client_words(a0:i64,a1:i64,a2:i64,a3:i64){std::hint::black_box((a0,a1,a2,a3));}
fn main(){let a=[false,true].map(|v|{let mut u=MyUninit{init:()};u.uninit=[v];let b=unsafe{u.uninit};b[0] as u32});__capture_client_words((std::mem::size_of::<MyUninit>())as i64,(std::mem::align_of::<MyUninit>())as i64,(a[0])as i64,(a[1])as i64);}
