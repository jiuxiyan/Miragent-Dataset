

fn main() {



    fn f(_x: &i32) {}

    let g: fn(*const i32) = unsafe { std::mem::transmute(f as fn(&i32)) };

    g(0usize as *const i32)

}
