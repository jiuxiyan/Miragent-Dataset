

fn main() {
    let p;
    p = 44 as *const i32;
    let x = unsafe { *p };
    panic!("this should never print: {}", x);
}
