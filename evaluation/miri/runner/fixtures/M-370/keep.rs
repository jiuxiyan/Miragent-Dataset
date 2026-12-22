// Preservation tests for M-370.




use std::num::NonZero;
use std::sync::atomic::{AtomicU32, Ordering};

static KEEP_PROBE_CALLS: AtomicU32 = AtomicU32::new(0);
static KEEP_PROBE_VALUE: AtomicU32 = AtomicU32::new(0);

fn keep_probe(x: NonZero<u32>) {
    KEEP_PROBE_CALLS.fetch_add(1, Ordering::SeqCst);
    KEEP_PROBE_VALUE.store(x.get(), Ordering::SeqCst);
}

#[test]
fn keep_call_invokes_argument_once() {
    KEEP_PROBE_CALLS.store(0, Ordering::SeqCst);
    KEEP_PROBE_VALUE.store(0, Ordering::SeqCst);
    call(keep_probe);
    __miragent_observe("obs1", KEEP_PROBE_CALLS.load(Ordering::SeqCst), 1, 0);
    __miragent_observe("obs2", KEEP_PROBE_VALUE.load(Ordering::SeqCst), 1, 2);
}

#[test]
fn keep_entry_completes_repeatedly() {
    let mut completed = 0;
    for _ in 0..8 {
        let ok = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| { main(); })).is_ok();
        completed += usize::from(ok);
    }
    __miragent_observe("obs3", completed, 8, 7);
}
