#![forbid(unsafe_code)]
// B248 r14 reorder RUSTSEC-2021-0050 soundness arm (identical on both arms).
// A fully safe ExactSizeIterator that lies about len(): it reports 3 but only
// yields 2 items. On reorder 1.0.3 the safe fn swap_index trusts len(), builds
// a 3-slot Vec through from_raw_parts_mut, writes only the 2 yielded slots and
// calls set_len(3), exposing the uninitialized third slot; reading the returned
// Vec is Miri UB (rc1). On reorder 1.1.0 swap_index is an unsafe fn, so this
// forbid(unsafe_code) program is rejected at compile time (E0133) and the
// unsound safe entry point cannot be reached.
struct LieIter {
    inner: std::vec::IntoIter<u32>,
    lie: usize,
}

impl Iterator for LieIter {
    type Item = u32;
    fn next(&mut self) -> Option<u32> {
        self.inner.next()
    }
}

impl ExactSizeIterator for LieIter {
    fn len(&self) -> usize {
        self.lie
    }
}

fn main() {
    let it = LieIter {
        inner: vec![0u32, 1u32].into_iter(),
        lie: 3,
    };
    let inverse = reorder::swap_index(it);
    // Slot index 2 was never written; set_len exposed it as an initialized u32.
    println!("exposed uninitialized slot = {}", inverse[2]);
}
