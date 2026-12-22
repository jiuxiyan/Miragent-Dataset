fn main(){let x=79;let p:*const i32=&x;let q:*const i32=std::ptr::null();let a=unsafe{deref_meta(&p)};let b=unsafe{deref_meta(&q)};println!("{:?} {:?} {} {}",a,b,std::ptr::eq(p,&x),q.is_null());}
