fn main(){let a=[71i32,71];let b=0xabcdu16;let x=unsafe{raw_to_ref(&a[1])};let y=unsafe{raw_to_ref(&b)};println!("{} {} {} {}",std::ptr::eq(x,&a[1]),*x,std::ptr::eq(y,&b),*y);}
