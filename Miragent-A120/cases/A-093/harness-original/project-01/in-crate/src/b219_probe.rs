#![forbid(unsafe_code)]
#![allow(missing_docs)]
// Safe generic forwarding wrapper; all unsafe stays in production util::mutate.
#[inline]
pub fn b219_mutate<T, F: FnOnce(T) -> T>(p: &mut T, f: F) {
    crate::util::mutate(p, f)
}
