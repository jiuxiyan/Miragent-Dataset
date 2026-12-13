#![forbid(unsafe_code)]
use nanorand::Rng;

fn main() {
    // One handle, used strictly in sequence: the mutable borrow ends before the next call.
    let mut a = nanorand::tls_rng();
    let v = a.generate::<u64>();
    let w = a.generate::<u64>();
    println!("seq v={} w={} handles=1", v % 3, w % 3);
}
