#[inline(never)]fn __capture_client_words(a0:i64,a1:i64,a2:i64){std::hint::black_box((a0,a1,a2));}
fn main(){let mut v=(17,-9);let x=*foo(&mut v);__capture_client_words((x)as i64,(v.0)as i64,(v.1)as i64);}
