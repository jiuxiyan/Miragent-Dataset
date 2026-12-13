#![forbid(unsafe_code)]
//! B221 default-off Miri probe. Reaches the crate-private AsciiStr through safe wrappers.
//! Every unsafe operation (the raw-pointer dereference) remains in production common.rs.
use crate::common::AsciiStr;

/// Negative trigger: an AsciiStr over an empty end-boundary slice of a real stack array.
/// On 0.2.1, `first()` unconditionally reads the one-past-end pointer (out-of-bounds UB);
/// on 0.2.2, `first()` observes is_empty and returns None without any dereference.
pub fn b221_first_over_empty_tail() {
    let buffer = [7u8];
    let ascii = AsciiStr::new(&buffer[1..1]);
    let _ = ascii.first();
}

/// Benign control: an in-bounds first byte; sound on both endpoints.
pub fn b221_first_in_bounds() {
    let buffer = [7u8];
    let ascii = AsciiStr::new(&buffer[..]);
    let _ = ascii.first();
}
