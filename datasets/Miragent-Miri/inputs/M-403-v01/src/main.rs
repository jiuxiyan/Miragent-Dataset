trait Trait {
    type Assoc;
    fn foo(&self) -> Self::Assoc;
}

impl<T: Copy> Trait for T {
    type Assoc = T;
    fn foo(&self) -> T {
        *self
    }
}

fn main() {
    let initial_value = 2;
    let v: Box<dyn Trait<Assoc = u8>> = Box::new(initial_value);
    let v: Box<dyn Trait<Assoc = bool>> = unsafe { std::mem::transmute(v) };

    if v.foo() {
        println!("huh");
    }
}
