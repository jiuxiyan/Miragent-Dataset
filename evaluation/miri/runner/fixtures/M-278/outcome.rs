#[inline(never)]fn __capture_client_words(a0:i64,a1:i64,a2:i64){std::hint::black_box((a0,a1,a2));}
fn main(){let mut a=[77i32,-37,13];callee(&mut a[1]);__capture_client_words((a[0])as i64,(a[1])as i64,(a[2])as i64);}
