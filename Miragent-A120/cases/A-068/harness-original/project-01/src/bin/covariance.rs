#![forbid(unsafe_code)]
// B248 r20 ref-swap RUSTSEC-2026-0528 arm 2 (byte-identical on both arms).
// 0.1.2 declares `phantom: PhantomData<&'a T>` on both RefSwap (src/lib.rs:60) and
// OptionRefSwap (:196). `PhantomData<&'a T>` is covariant in 'a, so a
// `RefSwap<'static, T>` silently coerces to `RefSwap<'short, T>`; storing a short-lived
// reference through that narrower view leaves the original 'static handle pointing at
// memory that is about to be freed. Loading through the 'static handle then yields a
// dangling reference: "pointer not dereferenceable: alloc407 has been freed, so this
// pointer is dangling", rc1.
// 0.1.4 declares `phantom: PhantomData<UnsafeCell<&'a T>>` (:63-65 and :224-226) with the
// comment "UnsafeCell makes in invariant in 'a", so the coercion is rejected before the
// program is accepted: "lifetime may not live long enough". Nothing executes.
use ref_swap::RefSwap;
use std::sync::atomic::Ordering;

fn shrink<'s, 'a: 's>(wide: &'s RefSwap<'a, u32>) -> &'s RefSwap<'s, u32> {
    wide
}

static ROOT: u32 = 11;

fn main() {
    let root: &'static u32 = &ROOT;
    let swap: RefSwap<'static, u32> = RefSwap::new(root);
    {
        let short_lived = 22u32;
        shrink(&swap).store(&short_lived, Ordering::SeqCst);
    }
    let dangling: &'static u32 = swap.load(Ordering::SeqCst);
    println!("ref-swap covariance reached: {}", *dangling);
}
