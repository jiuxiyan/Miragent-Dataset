#[inline(never)]fn __capture_client_words(a0:i64,a1:i64,a2:i64,a3:i64,a4:i64){std::hint::black_box((a0,a1,a2,a3,a4));}
fn main(){let mut a=-21i32;let mut b=[11i32,12,13];let p=b.as_mut_ptr();let q=the_other_function(&mut a,p);__capture_client_words((a)as i64,(p==q)as i64,(b[0])as i64,(b[1])as i64,(b[2])as i64);}
