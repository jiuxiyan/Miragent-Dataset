#![forbid(unsafe_code)]
// B248 r18 abox RUSTSEC-2020-0121 data-race arm (byte-identical on both arms).
// 0.4.0 declares `unsafe impl<T: Sized> Send for AtomicBox<T>` and
// `unsafe impl<T: Sized> Sync for AtomicBox<T>` with NO T: Send / T: Sync bound, so
// AtomicBox<Cell<i32>> -- a !Sync payload -- is itself Send + Sync. Sharing it as
// Arc<AtomicBox<Cell<i32>>> therefore compiles, and two threads reaching the same Cell
// through get() mutate one allocation with no synchronization: the data race this
// advisory describes, reported by Miri as interpreter UB (rc1).
// 0.4.1 adds `T: Send` / `T: Sync`, so the identical program is rejected at compile
// time (E0277 "`std::cell::Cell<i32>` cannot be shared between threads safely") and
// no UB is reachable. Both arms therefore exit rc1, for two different reasons; the
// receipt separates interpreter_ub_cells from compile_gate_cells accordingly.
use abox::AtomicBox;
use std::{cell::Cell, sync::Arc, thread};

fn main() {
    let shared: Arc<AtomicBox<Cell<i32>>> = Arc::new(AtomicBox::new(Cell::new(0)));
    let peer = Arc::clone(&shared);

    let t = thread::spawn(move || {
        for _ in 0..50 {
            let g = peer.get();
            let v = g.get();
            g.set(v + 1);
        }
    });

    for _ in 0..50 {
        let g = shared.get();
        let v = g.get();
        g.set(v + 1);
    }

    t.join().unwrap();
    let out = shared.get();
    println!("abox cell payload mutated across threads: {}", out.get());
}
