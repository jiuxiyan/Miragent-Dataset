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

    let mut rng = rand::rng();
    let mut chunk = [0u8; 1024];
    for _ in 0..70 {
        OUTER.store(true, Ordering::SeqCst);
        rng.fill_bytes(&mut chunk);
        OUTER.store(false, Ordering::SeqCst);
        BYTES.fetch_add(chunk.len(), Ordering::Relaxed);
        std::hint::black_box(&chunk);
    }

    println!(
        "ok bytes={} records={} reentries={}",
        BYTES.load(Ordering::Relaxed),
        RECORDS.load(Ordering::Relaxed),
        REENTRIES.load(Ordering::Relaxed)
    );
}
