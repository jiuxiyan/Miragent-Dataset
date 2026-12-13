#![forbid(unsafe_code)]
// B248 r18 abox RUSTSEC-2020-0121 legal control (byte-identical on both arms).
// Single-threaded get/replace_with over an i32 is well-defined on 0.4.0 and 0.4.1
// alike; the flawed Send/Sync impls are never exercised, so the control isolates the
// ordinary AtomicBox round-trip from the cross-thread payload question.
use abox::AtomicBox;

fn main() {
    let b = AtomicBox::new(1024_i32);
    assert_eq!(*b.get(), 1024);
    b.replace_with(|x| *x * 2);
    assert_eq!(*b.get(), 2048);
    println!("abox legal control clean: {}", *b.get());
}
