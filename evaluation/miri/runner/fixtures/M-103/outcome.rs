fn main(){let mut x=crate::Option::Some(std::num::NonZero::new(-17).unwrap());set_discriminant(&mut x);println!("{}",match x{crate::Option::Some(n)=>n.get(),crate::Option::None=>0});}
