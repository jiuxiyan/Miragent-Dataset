use std::mem;




trait Trait<T> {}
impl<T> Trait<T> for T {}

fn main() {
    let concrete_ref = &0;
    let x: &dyn Trait<i32> = concrete_ref;
    let _y: *const dyn Trait<u32> = unsafe { mem::transmute(x) };
}
