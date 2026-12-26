



fn main() {
    let mut x;
    x = 0i32;
    let z = &mut x as *mut i32;
    x.do_bad();
    unsafe {
        let _oof = *z;
    }
}

trait Bad {
    fn do_bad(&mut self) {

    }
}

impl Bad for i32 {}
