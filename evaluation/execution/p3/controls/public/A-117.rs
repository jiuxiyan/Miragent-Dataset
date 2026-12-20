#![forbid(unsafe_code)]
use obstack::Obstack;

fn main() {
    let storage = Obstack::new();
    let a = storage.push_copy(7u32);
    let b = storage.push_copy(11u32);
    let c = storage.push_copy(13u32);
    assert_eq!((*a, *b, *c), (7, 11, 13));
    *b += 2;
    *c += 4;
    assert_eq!((*a, *b, *c), (7, 13, 17));
    println!(
        "values={} {} {} debug_assertions={}",
        *a,
        *b,
        *c,
        cfg!(debug_assertions)
    );
}
