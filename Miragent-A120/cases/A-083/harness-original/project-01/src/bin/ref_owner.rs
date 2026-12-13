#![forbid(unsafe_code)]
// B248 r28 construction probe #2 (same bytes on both arms).
// Owners are non-owning references: `&T` / `&mut T` / `&[T]`, all AReffic, one pointer wide,
// and their drop glue is a no-op because the owner copy carries no allocation to free.
// This isolates the crate's owner-erasure storage from the pointer-owning cases, and checks
// whether any ARef family member can be constructed at all under default Stacked Borrows.
use reffers::{ARef, ARefs, ARefss};

fn main() {
    let arr = [21u32, 22, 23];
    let a: ARef<[u32]> = ARef::from(&arr[..]);
    assert_eq!(a.len(), 3);
    let m: ARef<u32> = a.map(|s| &s[1]);
    assert_eq!(*m, 22);

    let n = 24u32;
    let b: ARef<u32> = ARef::from(&n);
    assert_eq!(*b, 24);

    let s: ARefs<[u32]> = ARefs::from(&arr[..]);
    let s2: ARefs<u32> = s.map(|x| &x[2]);
    assert_eq!(*s2, 23);

    let ss: ARefss<[u32]> = ARefss::from(&arr[..]);
    let ss2: ARefss<u32> = ss.map(|x| &x[0]);
    assert_eq!(*ss2, 21);

    println!("reffers ref-owner construction reached end");
}
