fn main(){let a=Some(unsafe{NonZero(-9i32)});let b=Some(unsafe{NonZero(255u8)});println!("{} {} {} {}",std::mem::size_of_val(&a),std::mem::size_of_val(&b),a.unwrap().0,b.unwrap().0);}
