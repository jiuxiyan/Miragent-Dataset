#![forbid(unsafe_code)]
// B248 r17 stack RUSTSEC-2020-0042 out-of-bounds write arm (byte-identical on both arms).
// index 8 is past capacity 4. 0.3.0's Vector::insert has no upper-bound assert,
// so reserve(1) passes and the offset at vector.rs:55 runs past the array; Miri
// reports "in-bounds pointer arithmetic failed" (rc1, real interpreter UB).
// 0.3.1 adds `assert!(index <= len)` at vector.rs:53, so the same program catches
// the bad index, reports the rejection and stays rc0 with no UB reached.
// catch_unwind lets the fixed arm survive the assertion; mem::forget avoids the
// shared truncate/Drop Stacked Borrows violation unrelated to this advisory.
use stack::{ArrayVec, Vector};
use std::panic::{catch_unwind, AssertUnwindSafe};

fn main() {
    let mut v: ArrayVec<[u32; 4]> = ArrayVec::from([10u32, 20, 30, 40]);
    assert_eq!(v.pop(), Some(40u32));
    println!("len before = {}", v.len());
    let r = catch_unwind(AssertUnwindSafe(|| {
        v.insert(8, 99u32);
    }));
    println!("insert(8) rejected = {}", r.is_err());
    println!("len after = {}", v.len());
    std::mem::forget(v);
}
