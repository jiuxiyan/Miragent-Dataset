#[inline(never)]fn __capture_client_words(a0:i64,a1:i64,a2:i64,a3:i64,a4:i64,a5:i64,a6:i64){std::hint::black_box((a0,a1,a2,a3,a4,a5,a6));}
fn main(){let x=-31i32;let a:&dyn Baz=&x;let b:&dyn Bar=a;let c:&dyn Foo=b;__capture_client_words((a.c())as i64,(b.b())as i64,(c.a())as i64,(c.z())as i64,(c.y())as i64,(c.eq(&-31))as i64,(c.eq(&1))as i64);}
