#[inline(never)] fn __sample(a:usize,b:usize,c:u16,d:u16){std::hint::black_box((a,b,c,d));}
fn main(){
    for mid in [0usize,1,4,5]{
        let mut v=[91u16,8,17,23,31];
        let (a,b)=safe::split_at_mut(&mut v,mid);
        __sample(a.len(),b.len(),a.last().copied().unwrap_or(0),b.first().copied().unwrap_or(0));
    }
    let mut v:[u16;0]=[];let(a,b)=safe::split_at_mut(&mut v,0);
    __sample(a.len(),b.len(),0,0);
}
