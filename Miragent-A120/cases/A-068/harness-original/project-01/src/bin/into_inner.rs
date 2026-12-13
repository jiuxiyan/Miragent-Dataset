#![forbid(unsafe_code)]
// B248 r20 ref-swap RUSTSEC-2026-0528 arm 1 (byte-identical on both arms).
// 0.1.2 declares `pub fn into_inner(self) -> &'a T` (src/lib.rs:312) and its body is
//     let res = self.ptr.into_inner();
//     unsafe { &*res }            // :314
// with no null check. For an OptionRefSwap holding None the stored pointer is null, so
// this safe call materialises a reference to a null pointer and the deref below is UB:
// "pointer not dereferenceable: pointer must be dereferenceable for 4 bytes, but got
// null pointer", rc1.
// 0.1.4 changes the signature to `-> Option<&'a T>` (src/lib.rs:364) and branches on
// res.is_null(), so the very same program stops compiling: E0308, mismatch between
// `&u32` and `Option<&u32>`. Nothing executes on the fixed arm.
use ref_swap::OptionRefSwap;

fn main() {
    let swap: OptionRefSwap<'static, u32> = OptionRefSwap::new(None);
    let missing: &u32 = swap.into_inner();
    println!("ref-swap into_inner reached: {}", *missing);
}
