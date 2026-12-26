









fn main() {
    let mut initial_value = 0i32;
    let z = &mut initial_value as *mut i32;
    unsafe {
        *z = 1;
    }
    initial_value.do_bad();
    unsafe {
        *z = 2;
    }
}

trait Bad {
    fn do_bad(&mut self) {

    }
}

impl Bad for i32 {}
