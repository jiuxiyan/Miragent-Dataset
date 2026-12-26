


fn main() {

    let mut repetitions = 0..20;
    while let Some(_) = repetitions.next() {
        let x = [2u16, 3, 4];
        let x = &x[0] as *const _ as *const u32;

        let _x = unsafe { *x };
    }
}
