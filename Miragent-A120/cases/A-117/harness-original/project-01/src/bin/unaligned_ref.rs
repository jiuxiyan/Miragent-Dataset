#![forbid(unsafe_code)]
// B248 r16 obstack RUSTSEC-2020-0040 soundness arm (byte-identical on both arms).
// A #[repr(align(256))] type needs 256-byte alignment. On 0.1.3, State::alloc
// computes padding as `start_ptr % alignment` instead of the complement, so the
// tip only advances by the wrong amount and the byte pointer is cast to
// &mut LargeAlign without reaching alignment. Dev builds abort in the crate's own
// debug_assert_eq!(padding, 0); release builds silently build the unaligned
// reference, which Miri rejects as UB. 0.1.4 computes the correct padding, so this
// same program is clean on both profiles and the address is 256-aligned.
#[repr(align(256))]
#[derive(Copy, Clone)]
struct LargeAlign(u8);

fn main() {
    let o = obstack::Obstack::new();
    let lead: &mut u8 = o.push_copy(1u8);
    assert_eq!(*lead, 1);
    let r: &mut LargeAlign = o.push_copy(LargeAlign(2));
    let addr = r as *mut LargeAlign as usize;
    println!("extremely aligned ref addr = {:#x}", addr);
    assert!(addr % 256 == 0, "reference is not 256-byte aligned: {:#x}", addr);
    assert_eq!(r.0, 2);
}
