#[inline(never)]fn __capture_client_words(a0:i64,a1:i64,a2:i64){std::hint::black_box((a0,a1,a2));}
fn main(){let mut a=[-23i32];let p=a.as_ptr();let mut t=Thing{sli:&mut a};inner(&mut t);__capture_client_words((t.sli.as_ptr()==p)as i64,(t.sli.len())as i64,(t.sli[0])as i64);}
