

fn main() {



    fn f() -> *const i32 {
        0usize as *const i32
    }

    let g: fn() -> &'static i32;
    g = unsafe { std::mem::transmute(f as fn() -> *const i32) };

    let _x = g();

}
