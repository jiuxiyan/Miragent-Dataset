// B248 r35 defect arm 3 (byte-identical on both arms): extend on an empty heap.
// A heap that was never given any memory is then asked to grow. 0.10.1 takes `top` (null),
// wraps it in `NonNull::new_unchecked`, and writes a Hole at address 0 -- advisory bullet
// 3, "extend on an empty heap tried to construct a heap starting at address 0".
// This arm is reached through the crate's own `pub unsafe fn extend`, so it is an unsafe-API
// contract violation rather than a safe-code entry; the round labels it that way and does
// not claim otherwise.
// 0.10.2 asserts `!top.is_null()` with the message "tried to extend an empty heap".

use std::panic::{catch_unwind, AssertUnwindSafe};

use linked_list_allocator::Heap;

fn main() {
    let mut heap = Heap::empty();
    let caught = catch_unwind(AssertUnwindSafe(|| unsafe { heap.extend(16) })).is_err();
    println!("caught={} size={}", caught, heap.size());
}
