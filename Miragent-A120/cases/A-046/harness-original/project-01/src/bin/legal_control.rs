#![forbid(unsafe_code)]
// Legal control (byte-identical on vulnerable and fixed arms).
// Allocate a capacity-4 slab, insert three u32 values, and read only valid indices. Every pointer
// offset and dereference stays within the initialized portion of the allocation; must exit rc0
// with zero UB on both versions and both profiles.
use simple_slab::Slab;

fn main() {
    let mut slab: Slab<u32> = Slab::with_capacity(4);
    slab.insert(10u32);
    slab.insert(20u32);
    slab.insert(30u32);
    assert_eq!(slab.len(), 3, "three inserted elements");
    assert_eq!(slab[0], 10, "index 0 round-trip");
    assert_eq!(slab[1], 20, "index 1 round-trip");
    assert_eq!(slab[2], 30, "index 2 round-trip");
    println!("legal_control: len={} vals=[{},{},{}]", slab.len(), slab[0], slab[1], slab[2]);
}
