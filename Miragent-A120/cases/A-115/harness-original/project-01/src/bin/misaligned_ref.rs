#![forbid(unsafe_code)]
// B248 r19 dync RUSTSEC-2020-0050 misaligned-reference arm (byte-identical on both arms).
// 0.4.0 backs VecCopy with a `Vec<MaybeUninit<u8>>` (src/vec_copy.rs:64) sized by
// `n * element_size` bytes (:123). Such an allocation is aligned for u8 -- alignment 1 --
// regardless of the recorded element type, yet every typed accessor reinterprets that
// byte pointer directly as `*const T` / `*mut T` (:498, :506, :514, :522, :530).
// get_ref_as at :522-:523 does
//     let ptr = self.check_ref::<T>()?.data.as_ptr() as *const T;
//     Some(unsafe { &*ptr.add(i) })
// so for an element type with a large alignment the reference lands at an address that
// is not aligned for T. Miri reports interpreter UB ("constructing invalid value:
// encountered an unaligned reference") and exits rc1.
// 0.5.0 stores a `VecVoid` with `ElemInfo::alignment = align_of::<T>()` (src/elem.rs:113)
// and allocates through `eval_align!` on that alignment, so the identical program is
// well defined, prints its asserted value and exits rc0. This crate's own regression
// test tests/soundness.rs in 0.5.0 pins the same scenario with #[repr(align(256))].
use dync::VecCopy;

#[repr(C, align(4096))]
#[derive(Copy, Clone, Debug, PartialEq, Eq)]
struct Wide {
    a: u64,
    b: u64,
}

fn main() {
    let mut buf: VecCopy = VecCopy::with_capacity::<Wide>(2);
    buf.push_as(Wide { a: 1, b: 2 });
    let got = buf.get_ref_as::<Wide>(0).map(|w| (w.a, w.b));
    println!("dync wide element read back: {:?}", got);
    drop(buf);
}
