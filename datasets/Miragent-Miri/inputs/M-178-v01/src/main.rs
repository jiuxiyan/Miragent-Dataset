fn main() {
    fn filled_array<T: Copy, const N: usize>(item: T) -> [T; N] { [item; N] }
    let v = filled_array::<_, 4>(0i8);
    let x = &v as *const i8;
    let x = unsafe { x.offset(5) };
    panic!("this should never print: {:?}", x);
}
