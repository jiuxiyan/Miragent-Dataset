fn main(){let a=9;let mut b=std::cell::Cell::new(71);safe(&a,&mut b);println!("{} {}",a,b.get());}
