#[inline(never)] fn __capture_client_words(v0:i64,v1:i64,v2:i64,v3:i64,v4:i64,v5:i64){std::hint::black_box((v0,v1,v2,v3,v4,v5,));}
fn main(){
let v=i32::MIN;let w=31i32;let raw=Box::into_raw(Box::new(-1i32));
        let first=unsafe{test(Box::from_raw(raw),&v)};
        let first_value=unsafe{*raw};
        let next=unsafe{test(Box::from_raw(raw),&w)};
        let owned=unsafe{Box::from_raw(raw)};
        let end=*owned;drop(owned);
__capture_client_words((first) as i64,(first_value) as i64,(next) as i64,(end) as i64,(v) as i64,(w) as i64);
}
