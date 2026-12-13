// B248 r35 clean control (byte-identical on both arms): a legal allocation.
// An aligned 1024-byte region, the safe `from_slice`, then one 256-byte allocation with
// align 8 through the safe `allocate_first_fit`. Both arms must succeed and report the same
// geometry; if they diverge, the difference in this round is not about the write ordering.

use std::alloc::Layout;

use linked_list_allocator::Heap;

use std::mem::MaybeUninit;

const N: usize = 1024;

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
    let sub = region(0, 1024);
    let mut heap = Heap::from_slice(sub);
    let layout = Layout::from_size_align(256, 8).expect("valid layout");
    let alloc_ok = heap.allocate_first_fit(layout).is_ok();
    println!("alloc_ok={} size={} used={} free={}", alloc_ok, heap.size(), heap.used(), heap.free());
}
