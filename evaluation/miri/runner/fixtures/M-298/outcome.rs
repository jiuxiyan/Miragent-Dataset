fn main(){let mut a=9i32;let mut b=-41i32;Bad::do_bad(&mut a);let d:&mut dyn Bad=&mut b;d.do_bad();println!("{} {}",a,b);}
