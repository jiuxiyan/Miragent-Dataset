#[inline(never)] fn __capture_client_words(v0:i64,v1:i64,v2:i64,v3:i64){std::hint::black_box((v0,v1,v2,v3,));}
fn main(){
let mut cells=[23i32,i32::MIN,11];
        unsafe { LEAK=&mut cells[1] as *mut i32; unknown_code_2(); LEAK=std::ptr::null_mut(); }
        let mid=cells[1];
        unsafe { LEAK=&mut cells[2] as *mut i32; unknown_code_2(); LEAK=std::ptr::null_mut(); }
__capture_client_words((mid) as i64,(cells[0]) as i64,(cells[1]) as i64,(cells[2]) as i64);
}
