#![forbid(unsafe_code)]

use std::sync::atomic::{AtomicBool, AtomicUsize, Ordering};
use rand::RngCore;

static OUTER: AtomicBool = AtomicBool::new(false);
static REENTRY: AtomicBool = AtomicBool::new(true);
static RECORDS: AtomicUsize = AtomicUsize::new(0);
static REENTRIES: AtomicUsize = AtomicUsize::new(0);
static BYTES: AtomicUsize = AtomicUsize::new(0);

struct L;

impl log::Log for L {
    fn enabled(&self, _: &log::Metadata) -> bool {
        true
    }
    fn log(&self, r: &log::Record) {
        RECORDS.fetch_add(1, Ordering::Relaxed);
        let _ = r.args();
        // Re-entry is only attempted when this bin enables it and the enclosing RngCore
        // call is still on the stack.
        if !REENTRY.load(Ordering::SeqCst) || !OUTER.load(Ordering::SeqCst) {
            return;
        }
        REENTRIES.fetch_add(1, Ordering::Relaxed);
        let mut inner = rand::rng();
        let _ = inner.next_u32();
    }
    fn flush(&self) {}
}

static LOGGER: L = L;

fn main() {
    log::set_logger(&LOGGER).unwrap();
    log::set_max_level(log::LevelFilter::Trace);

    // The logger may re-enter, but `OUTER` is never raised here, so it cannot do so
    // while a call is live; the two handles are used strictly one after the other.
    let mut rng = rand::rng();
    for _ in 0..1500 {
        let v = rng.next_u64();
        BYTES.fetch_add(8, Ordering::Relaxed);
        std::hint::black_box(v);
        let mut second = rand::rng();
        let w = second.next_u32();
        BYTES.fetch_add(4, Ordering::Relaxed);
        std::hint::black_box(w);
    }

    println!(
        "ok bytes={} records={} reentries={}",
        BYTES.load(Ordering::Relaxed),
        RECORDS.load(Ordering::Relaxed),
        REENTRIES.load(Ordering::Relaxed)
    );
}
