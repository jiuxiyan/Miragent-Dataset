fn main(){let b=Box::new(std::cell::Cell::new(254));let p=std::ptr::from_ref(&*b);println!("{}",helper(b,p));}
