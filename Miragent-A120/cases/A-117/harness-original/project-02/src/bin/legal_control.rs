#![forbid(unsafe_code)]
// B248 r16 obstack RUSTSEC-2020-0040 legal control (byte-identical on both arms).
// push_copy over align-1 and align-2 integers needs no padding at all: the slab is
// already usize-aligned, so 0.1.3's wrong `start % alignment` happens to equal the
// correct padding (0) and both versions behave identically and cleanly.
use obstack::Obstack;

fn main() {
    let o = Obstack::new();
    let a: &mut u8 = o.push_copy(7u8);
    let b: &mut u16 = o.push_copy(9u16);
    let c: &mut u32 = o.push_copy(11u32);
    assert_eq!(*a, 7);
    assert_eq!(*b, 9);
    assert_eq!(*c, 11);
    println!("obstack legal control clean: {} {} {}", *a, *b, *c);
}
