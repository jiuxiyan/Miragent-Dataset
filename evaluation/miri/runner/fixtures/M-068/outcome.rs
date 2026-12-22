#[inline(never)] fn __capture_client_words(v0:i64,v1:i64,v2:i64,v3:i64,v4:i64,v5:i64){std::hint::black_box((v0,v1,v2,v3,v4,v5,));}
fn main(){
let mut a=51i32;let mut b=-609i32;
        fill(&mut a);let first=unsafe{LEAK}==std::ptr::addr_of!(a).addr();evil();
        let keep=unsafe{LEAK}==std::ptr::addr_of!(a).addr();
        fill(&mut b);let next=unsafe{LEAK}==std::ptr::addr_of!(b).addr();evil();
        let latest=unsafe{LEAK}==std::ptr::addr_of!(b).addr();
        unsafe{LEAK=0;}
__capture_client_words((first) as i64,(keep) as i64,(next) as i64,(latest) as i64,(a) as i64,(b) as i64);
}
