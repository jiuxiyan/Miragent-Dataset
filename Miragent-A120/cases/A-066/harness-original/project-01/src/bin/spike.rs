//! B230 minimal self-referential spike for ouroboros RUSTSEC-2023-0042.
//!
//! Safe-only. A `Box<i32>` owner is borrowed by a self-referential field. On
//! drop, 0.15.0's generated code keeps the borrowed reference valid for a
//! function call after the referent has begun dropping, which the current Miri
//! reference-validity check rejects (the `'this -> 'static` erasure problem).
//! 0.16.0 stores the struct as `MaybeUninit` bytes so no dangling reference
//! crosses the drop boundary.
#![forbid(unsafe_code)]

use ouroboros::self_referencing;

#[self_referencing]
struct SelfRef {
    owner: Box<i32>,
    #[borrows(owner)]
    borrower: &'this i32,
}

fn main() {
    let value = SelfRefBuilder {
        owner: Box::new(42),
        borrower_builder: |o: &Box<i32>| &**o,
    }
    .build();

    value.with_borrower(|r| assert_eq!(**r, 42));
    println!("B230_SPIKE_BEFORE_DROP");
    drop(value);
    println!("B230_SPIKE_DONE");
}
