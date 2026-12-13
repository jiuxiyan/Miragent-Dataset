//! B230 benign ownership control (same Miri environment as the negative probe).
//!
//! Safe-only and independent of ouroboros. It mirrors the negative probe's
//! `Box<i32>` owner but follows ordinary Rust borrow discipline: the shared
//! reference ends in an inner scope BEFORE the owner is dropped, so no
//! reference crosses the deallocation point. This must be Miri-clean under both
//! toolchain endpoints, showing that ordinary drop ordering is not flagged and
//! that the negative differential is specific to ouroboros' generated
//! self-referential drop.
#![forbid(unsafe_code)]

fn main() {
    let owner = Box::new(42);
    {
        let r: &i32 = &*owner;
        assert_eq!(*r, 42);
    } // `r` dies here, before the owner.
    drop(owner); // no dangling reference is live at deallocation
    println!("B230_LEGAL_CLEAN");
}
