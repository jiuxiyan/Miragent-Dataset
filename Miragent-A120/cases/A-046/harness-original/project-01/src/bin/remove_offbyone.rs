#![forbid(unsafe_code)]
// RUSTSEC-2020-0039 off-by-one probe (byte-identical source on both arms; only simple-slab differs).
// A capacity-2 slab holds exactly two elements (len 2, allocation size = 2 * sizeof(u32)).
// remove(0) is in range, but the vulnerable 0.3.2 computes the "last element" pointer as
// mem.offset(self.len) == offset(2), one past the allocation end, then ptr::read()s it (Miri
// out-of-bounds / uninitialized UB, rc1). The fixed 0.3.3 uses offset(self.len - 1) == offset(1),
// the genuine last element, and returns cleanly (rc0).
use simple_slab::Slab;

fn main() {
    let mut slab: Slab<u32> = Slab::with_capacity(2);
    slab.insert(100u32);
    slab.insert(200u32);
    let removed = slab.remove(0usize);
    println!("remove_offbyone: removed={removed} remaining_len={}", slab.len());
}
