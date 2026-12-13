#![forbid(unsafe_code)]
// B248 r28 characterisation bin (same bytes on both arms, NOT scored as defect evidence).
// Records what happens when the ARef family is given a *pointer-owning* owner (Vec / String / Box)
// instead of a borrowed one. The crate stores the owner through `ptr::copy` into an untyped
// `ARefStorage` and later reads the target back through `unsafe { &*self.target }`
// (src/aref.rs:236). Under default Stacked Borrows that read loses the provenance of the moved
// owner, so this bin is expected to be rejected. It is kept separate from legal_control so the
// scored differential never depends on it, and it is reported as a pre-existing structural
// property of the crate rather than as evidence of the advisory.
use reffers::{ARef, ARefs, ARefss};

fn main() {
    let v: ARef<[u32]> = ARef::from(vec![1u32, 2, 3]);
    assert_eq!(v.len(), 3);
    let s: ARef<str> = ARef::from(String::from("reffers"));
    assert_eq!(&*s, "reffers");
    let ss: ARefss<str> = ARefss::from(String::from("thread-safe"));
    assert_eq!(&*ss, "thread-safe");
    let b: ARef<u32> = ARef::new(Box::new(41u32));
    assert_eq!(*b, 41);
    let as_refs: ARefs<u32> = ARefs::new(Box::new(42u32));
    assert_eq!(*as_refs, 42);
    println!("reffers pointer-owner construction reached end");
}
