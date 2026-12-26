static mut PTR: *mut u8 = 0 as *mut _;

fn fun1(x: &mut u8) {
    unsafe {
        PTR = x;
    }
}

fn fun2() {

    let _x = unsafe { *PTR };
}

fn main() {
    let mut val;
    val = 0;
    let val = &mut val;
    fun1(val);
    *val = 2;
    fun2();
}
