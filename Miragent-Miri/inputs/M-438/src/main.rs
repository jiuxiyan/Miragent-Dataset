fn main() {

    let x = &() as *const () as *const i8;
    let _val = unsafe { *x };
}
