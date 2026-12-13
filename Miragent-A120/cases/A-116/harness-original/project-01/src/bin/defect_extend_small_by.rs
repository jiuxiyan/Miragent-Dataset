// B248 r35 defect arm 2 (byte-identical on both arms): undersized extension.
// A properly aligned 64-byte heap is constructed through the safe `from_slice`, then grown
// by one byte through the crate's own `pub unsafe fn extend(&mut self, by: usize)`.
// `extend` forwards to `HoleList::deallocate`, which runs `align_layout`, raises the
// 1-byte size to `min_size()` = 16, then writes a full 16-byte Hole at the old top.
// The old top sits exactly at the end of the 64-byte backing region, so the metadata write
// is 16 bytes past the end of the region. This is advisory bullet 2: a size smaller than
// two `usize`s is rounded up to the minimum and produces an out-of-bounds write.
// 0.10.2 accumulates it in `pending_extend` and returns without writing when the request
// is below `min_size()`.

use std::panic::{catch_unwind, AssertUnwindSafe};

use linked_list_allocator::Heap;

use std::mem::MaybeUninit;

const N: usize = 64;

/// The scratch region is 8-aligned on purpose: `align_of::<Hole>()` is 8, and a region whose
/// base is already aligned is the layout a real caller would hand over, so any padding the
/// crate inserts is the crate's own doing rather than an artefact of the probe.
#[repr(align(8))]
struct Scratch([MaybeUninit<u8>; N]);

static mut SCRATCH: Scratch = Scratch([MaybeUninit::uninit(); N]);

/// A `'static` view of `SCRATCH[off..off + len]`. A static rather than a heap allocation is
/// deliberate: on the arm that panics before handing the region back, a heap block would trip
/// Miri's leak checker, and silencing that with `-Zmiri-ignore-leaks` would weaken the matrix.
fn region(off: usize, len: usize) -> &'static mut [MaybeUninit<u8>] {
    assert!(off + len <= N, "region out of range");
    unsafe {
        std::slice::from_raw_parts_mut(
            std::ptr::addr_of_mut!(SCRATCH).cast::<MaybeUninit<u8>>().add(off),
            len,
        )
    }
}

fn main() {
    let sub = region(0, 64);
    let mut heap = Heap::from_slice(sub);
    let caught = catch_unwind(AssertUnwindSafe(|| unsafe { heap.extend(1) })).is_err();
    println!("caught={} size={}", caught, heap.size());
}
