fn main(){let target=std::cell::Cell::new(91u8);let x=helper(Box::new(std::cell::Cell::new(200)),&target);println!("{} {}",x,target.get());}
