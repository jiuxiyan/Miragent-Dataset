#![forbid(unsafe_code)]
fn main() {
    let mut count:smallbox::SmallBox<u32,smallbox::space::S8> = smallbox::SmallBox::new(12);
    *count += 10; assert_eq!(*count,22);
    println!("{}", *count);
}
