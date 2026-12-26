


fn main() {

    for _ in 0..20 {
        let x;
        x = [2u16, 3, 4, 5];
        let x = &x[0] as *const _ as *const *const u8;


        let _x = unsafe { *x };
    }
}
