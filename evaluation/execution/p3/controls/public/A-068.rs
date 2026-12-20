#![forbid(unsafe_code)]
use ref_swap::{OptionRefSwap, RefSwap};
use std::sync::atomic::Ordering::SeqCst;

fn main() {
    static A: u32 = 11;
    static B: u32 = 22;
    let slot = RefSwap::new(&A);
    assert_eq!(*slot.load(SeqCst), 11);
    slot.store(&B, SeqCst);
    assert_eq!(*slot.load(SeqCst), 22);
    let opt = OptionRefSwap::new(Some(&B));
    assert_eq!(opt.load(SeqCst), Some(&22));
    opt.store(Some(&A), SeqCst);
    assert_eq!(opt.load(SeqCst), Some(&11));
    assert_eq!(*slot.load(SeqCst), 22);
    println!("slot=11,22 optional=Some(22),Some(11) retained=22");
}
