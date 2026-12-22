fn main(){let mut a=-9i32;let mut b=71i32;a.do_bad();let d:&mut dyn Bad=&mut b;d.do_bad();println!("{} {}",a,b);}
