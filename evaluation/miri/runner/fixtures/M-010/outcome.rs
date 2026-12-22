fn main(){let first=781u32;let mut alias=&first;let mut second=781u32;let p=std::ptr::from_ref(&second);retarget(&mut alias,&mut second);println!("{} {}",*alias,std::ptr::eq(alias,p));}
