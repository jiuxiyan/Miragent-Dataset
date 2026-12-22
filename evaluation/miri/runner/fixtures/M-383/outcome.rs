#[inline(never)]fn __capture_client_words(a0:i64,a1:i64,a2:i64,a3:i64){std::hint::black_box((a0,a1,a2,a3));}
fn main(){let a=[E::C,E::A,E::B,E::C];for v in &a{cast(v)}let res=a.map(|v|v as u32);__capture_client_words((res[0])as i64,(res[1])as i64,(res[2])as i64,(res[3])as i64);}
