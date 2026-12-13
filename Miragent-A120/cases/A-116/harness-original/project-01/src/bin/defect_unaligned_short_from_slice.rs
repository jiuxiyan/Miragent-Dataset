// B248 r35 linked_list_allocator RUSTSEC-2022-0063 defect arm 1 (byte-identical on both arms).
// A 24-byte 8-aligned scratch block; the slice handed to `Heap::from_slice` starts one byte
// past that block and is 17 bytes long, so its first byte is misaligned and only 17 bytes
// belong to it. `from_slice` is a SAFE `pub fn`; its documented contract only asks for a
// `&'static mut [MaybeUninit<u8>]` and never mentions alignment or a minimum length.
// 0.10.1 aligns the bottom up to `align_of::<Hole>()` (8) and then writes a 16-byte Hole
// there, subtracting only the padding from the recorded size. 17 - 7 = 10 < 16, so the
// write runs past the end of the caller-provided region -> out-of-bounds write, with no
// unsafe block anywhere in the caller except taking the scratch view itself.
// 0.10.2 computes `aligned_hole_size` first and asserts it is at least `size_of::<Hole>()`,
// so the same program panics without writing anything.

use std::panic::{catch_unwind, AssertUnwindSafe};

use linked_list_allocator::Heap;

use std::mem::MaybeUninit;

const N: usize = 24;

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
    let mut slot: Option<&'static mut [MaybeUninit<u8>]> = Some(region(1, 17));
    let caught = catch_unwind(AssertUnwindSafe(|| {
        let sub = slot.take().expect("region already consumed");
        Heap::from_slice(sub).size()
    }))
    .is_err();
    println!("caught={}", caught);
}
