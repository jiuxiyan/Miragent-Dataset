


fn main() {

    for i in 0..20 {
        let x;
        x = i as u8;
        let x = &x as *const _ as *const [u32; 0];

        let _x = unsafe { *x };
    }
}
