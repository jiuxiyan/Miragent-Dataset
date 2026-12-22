fn main(){let mut a=Foo(0xffffffff);let x=a.add(1);let y=a.add(0xffffffff00000000);println!("{} {} {}",x,y,a.0);}
