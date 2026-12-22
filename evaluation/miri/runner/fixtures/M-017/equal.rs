#[inline(never)] fn __sample(a:u16,b:u16,c:u16,d:u16){std::hint::black_box((a,b,c,d));}
fn main(){
    let mut v=[41u16,5,11,71,101,3,23,2];
    let (a,b)=safe::split_at_mut(&mut v,4);
    let first=a.first().copied().unwrap_or(0);
    let last=b.last().copied().unwrap_or(0);
    if let Some(t)=a.last_mut(){*t=79;}
    if let Some(t)=b.first_mut(){*t=13;}
    __sample(first,last,v[3],v[4]);
}
