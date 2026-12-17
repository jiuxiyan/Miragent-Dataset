//! Supplementary normal-function check for fast-able's thread pool scheduling.
//!
//! Maintainer input, not an original test. `spawn`, `spawn_fast` and `spawn_is_fast`
//! must run every submitted task, a remembered fast-thread slot is reused only while
//! it exists (and, with the `thread_dispatch` feature, while it is not overloaded),
//! and anything else takes the existing fallback selection. Runs natively only: the
//! pool reads and writes its core-affinity file and queries the core count, which the
//! Miri sandbox does not support.
#![forbid(unsafe_code)]

use fast_able::fast_thread_pool::{init, ThreadPool};
use std::sync::atomic::{AtomicUsize, Ordering};
use std::sync::Arc;
use std::time::{Duration, Instant};

fn wait_for(count: &AtomicUsize, want: usize) -> bool {
    let deadline = Instant::now() + Duration::from_secs(60);
    while count.load(Ordering::SeqCst) < want && Instant::now() < deadline {
        std::thread::sleep(Duration::from_millis(2));
    }
    count.load(Ordering::SeqCst) >= want
}

fn run() -> String {
    let mut out = String::new();
    macro_rules! ok {
        ($name:expr, $good:expr) => { ok!($name, $good, "") };
        ($name:expr, $good:expr, $detail:expr) => {
            out.push_str(&format!("{} {}{}\n", if $good { "ok" } else { "FAIL" }, $name, $detail))
        };
    }
    init();
    let pool = Arc::new(ThreadPool::new(1, 2));
    let fast_len = pool.threads_fast.len();
    ok!("P0 pool created", fast_len >= 1 && !pool.threads_share.is_empty(), &format!(" share={} fast={}", pool.threads_share.len(), fast_len));
    let count = Arc::new(AtomicUsize::new(0));
    let ids = [1000001i32, 1000002, 7, 600000, 999999];
    let bump = |c: &Arc<AtomicUsize>| {
        let c = c.clone();
        move || {
            c.fetch_add(1, Ordering::SeqCst);
        }
    };
    // Every entry point, first without and then with a remembered slot.
    for name in ["P1 first submission", "P1 repeated submission"] {
        let before = count.load(Ordering::SeqCst);
        for i7 in ids {
            pool.spawn(i7, bump(&count));
            pool.spawn_fast(i7, bump(&count));
            pool.spawn_is_fast(i7, true, bump(&count));
            pool.spawn_is_fast(i7, false, bump(&count));
        }
        ok!(name, wait_for(&count, before + 20), &format!(" ran {}", count.load(Ordering::SeqCst) - before));
    }
    let remembered: Vec<Option<usize>> = ids.iter().map(|&i7| pool.threads_fast_idx[i7].load()).collect();
    ok!("P2 remembered slots exist", remembered.iter().all(|s| s.map_or(false, |i| i < fast_len)), &format!(" {remembered:?}"));

    // A remembered slot that does not exist falls back to a fresh selection instead of ending in a panic.
    for &i7 in &ids {
        pool.threads_fast_idx[i7].store(Some(fast_len + 1000));
    }
    let before = count.load(Ordering::SeqCst);
    for i7 in ids {
        pool.spawn_fast(i7, bump(&count));
        pool.spawn_is_fast(i7, true, bump(&count));
    }
    ok!("P3 missing remembered slot falls back", wait_for(&count, before + 10));
    let replaced: Vec<Option<usize>> = ids.iter().map(|&i7| pool.threads_fast_idx[i7].load()).collect();
    ok!("P3 fallback stores an existing slot", replaced.iter().any(|s| s.map_or(false, |i| i < fast_len)), &format!(" {replaced:?}"));

    // With thread_dispatch, a slot whose queue is over the limit is left alone and the task goes elsewhere;
    // without the feature the slot is used as before. Either way the task runs.
    let slot = pool.threads_fast.get_uncheck(0).unwrap();
    let old = slot.count.load();
    slot.count.store(5000);
    drop(slot);
    for &i7 in &ids {
        pool.threads_fast_idx[i7].store(Some(0));
    }
    let before = count.load(Ordering::SeqCst);
    for i7 in ids {
        pool.spawn_fast(i7, bump(&count));
    }
    let ran = wait_for(&count, before + 5);
    let slot = pool.threads_fast.get_uncheck(0).unwrap();
    let after = slot.count.load();
    slot.count.store(old);
    drop(slot);
    ok!("P4 overloaded slot does not lose tasks", ran, &format!(" count after {} of 5000", after));

    // A healthy remembered slot is used again.
    let before = count.load(Ordering::SeqCst);
    for i7 in ids {
        pool.threads_fast_idx[i7].store(Some(1 % fast_len));
        pool.spawn_fast(i7, bump(&count));
    }
    ok!("P5 healthy remembered slot reused", wait_for(&count, before + 5) && count.load(Ordering::SeqCst) >= before + 5);
    out
}

fn main() {
    let report = run();
    print!("{report}");
    if report.contains("FAIL") {
        std::process::exit(1);
    }
    println!("pass");
}
