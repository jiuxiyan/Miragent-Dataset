#[inline(never)]fn __capture_client_words(a0:i64,a1:i64,a2:i64,a3:i64){std::hint::black_box((a0,a1,a2,a3));}
fn main(){let mut data=[9u8,23,61];let mut a=7u8;unsafe{access_after_sub_1(&mut data[1],&mut a)};__capture_client_words((data[0])as i64,(data[1])as i64,(data[2])as i64,(a)as i64);}
