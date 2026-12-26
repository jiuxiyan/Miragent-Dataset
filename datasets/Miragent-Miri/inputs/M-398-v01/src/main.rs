#[repr(u32)]
#[derive(Debug)]
enum Bool {
    True,
}

fn evil(x: &mut Bool) {
    let x = x as *mut _ as *mut u32;
    unsafe { *x = 44 };
}

#[rustfmt::skip]
fn main() {
    let mut x;
    x = Bool::True;
    evil(&mut x);
    let y = x;

    println!("{:?}", y);
}
