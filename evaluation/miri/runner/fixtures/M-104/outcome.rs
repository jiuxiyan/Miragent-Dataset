fn main(){let a=[Foo::Var2(false),Foo::Var2(true),Foo::Var1,Foo::Var3];let b=a.map(|x|unsafe{std::mem::transmute::<Foo,u8>(x)});println!("{} {}",u32::from_le_bytes(b),a[2]==a[3]);}
