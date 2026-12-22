fn main(){let a=std::cell::Cell::new(33u32);let x:&dyn Trait<for<'a> fn(&'a ())>=&a;let y:&dyn Trait<for<'a> fn(&'a ())>=&();x.foo();y.foo();println!("{}",a.get());}
