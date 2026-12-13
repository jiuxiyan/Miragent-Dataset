#![forbid(unsafe_code)]
// B248 r20 ref-swap legal control (byte-identical on both arms).
// Every stored reference is genuinely 'static (a real `static` item), so nothing here depends on
// the variance of the marker or on the null representation of a missing value: this bin
// isolates the ordinary store/load/swap pipeline from both defects, and it must be clean
// on 0.1.2 and 0.1.4 alike.
use ref_swap::{OptionRefSwap, RefSwap};
use std::sync::atomic::Ordering;

static A: u32 = 11;
static B: u32 = 22;

fn main() {
    let a: &'static u32 = &A;
    let b: &'static u32 = &B;

    let swap: RefSwap<'static, u32> = RefSwap::new(a);
    let before = *swap.load(Ordering::SeqCst);
    swap.store(b, Ordering::SeqCst);
    let after = *swap.load(Ordering::SeqCst);

    let opt: OptionRefSwap<'static, u32> = OptionRefSwap::new(Some(b));
    let opt_load = opt.load(Ordering::SeqCst).map(|v| *v);
    opt.store(Some(a), Ordering::SeqCst);
    let opt_after = opt.load(Ordering::SeqCst).map(|v| *v);

    println!("ref-swap legal control clean: {} {} {:?} {:?}", before, after, opt_load, opt_after);
}
