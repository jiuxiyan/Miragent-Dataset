// B248 r35 state probe (byte-identical on both arms): observe, do not compare.
// An 8-byte region is handed to the safe `from_slice`. 8 is below `min_size()` = 16, and
// 0.10.1 answers by returning an empty heap: bottom and top stay null, size reads 0, and
// the caller-provided memory is silently dropped. Nothing is invalid yet, so this bin is
// rc0 on 0.10.1 -- the defect here is a silent contract break, not UB.
// 0.10.2 rejects the same call with `assert!(hole_size >= size_of::<Hole>())`, and the Heap
// constructor no longer carries a "too small, therefore empty" branch at all.
// The printed line is what separates the two arms without any UB: caught=false with a null
// bottom on 0.10.1, caught=true on 0.10.2.

use std::panic::{catch_unwind, AssertUnwindSafe};

use linked_list_allocator::Heap;

use std::mem::MaybeUninit;

const N: usize = 8;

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
    let mut slot: Option<&'static mut [MaybeUninit<u8>]> = Some(region(0, 8));
    let (caught, bottom_is_null, size) = match catch_unwind(AssertUnwindSafe(|| {
        let sub = slot.take().expect("region already consumed");
        let heap = Heap::from_slice(sub);
        (heap.bottom().is_null(), heap.size())
    })) {
        Ok((bn, sz)) => (false, bn, sz),
        Err(_) => (true, true, 0),
    };
    println!("caught={} bottom_is_null={} size={}", caught, bottom_is_null, size);
}
