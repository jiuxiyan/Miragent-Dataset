


unsafe fn make_ref<'a>(x: *mut i32) -> &'a mut i32 {
    &mut *x
}

fn main() {
    unsafe {
        let x = make_ref(&mut 0);
        let val;
        val = *x;
        println!("{}", val);
    }
}
