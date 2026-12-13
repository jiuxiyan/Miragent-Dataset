#![forbid(unsafe_code)]
// B248 r17 stack RUSTSEC-2020-0042 legal control (byte-identical on both arms).
// ArrayVec::from seeds len from fully initialized elements, so the crate's
// mem::uninitialized() path is never taken; pop() then insert(1) stays in bounds
// on 0.3.0 and 0.3.1 alike. mem::forget skips ArrayVec's Drop, whose pointer
// reuse violates Stacked Borrows identically on both versions and is unrelated
// to this advisory -- it must not be allowed to mask the control's verdict.
use stack::{ArrayVec, Vector};

fn main() {
    let mut v: ArrayVec<[u32; 4]> = ArrayVec::from([10u32, 20, 30, 40]);
    assert_eq!(v.pop(), Some(40u32));
    v.insert(1, 15u32);
    let got: Vec<u32> = v.iter().cloned().collect();
    assert_eq!(got, vec![10, 15, 20, 30]);
    println!("stack legal control clean: {:?}", got);
    std::mem::forget(v);
}
