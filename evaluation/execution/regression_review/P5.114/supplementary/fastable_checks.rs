//! Supplementary normal-function check for fast-able's `SyncVec` and `CachePackage`.
//!
//! Maintainer input, not an original test: elements are read, updated and iterated
//! as before, a missing index is reported as `None`, and iteration is not blocked
//! by a concurrent writer. The thread pool is covered by `fastable_pool_checks`,
//! which needs file and core-affinity system calls and therefore runs natively only.
#![forbid(unsafe_code)]

use fast_able::cache::CachePackage;
use fast_able::sync_vec;
use fast_able::vec::SyncVec;
use std::sync::mpsc;
use std::thread::JoinHandle;
use std::time::Duration;

/// Joins a thread within a time limit, so that a deadlock shows up as a failure instead of a hang.
fn within<T: Send + 'static>(handle: JoinHandle<T>) -> Option<T> {
    let (tx, rx) = mpsc::channel();
    std::thread::spawn(move || {
        let _ = tx.send(handle.join());
    });
    rx.recv_timeout(Duration::from_secs(if cfg!(miri) { 1200 } else { 120 })).ok()?.ok()
}

/// A default value records the thread that built it.
struct Item {
    made_on: std::thread::ThreadId,
}

impl Default for Item {
    fn default() -> Self {
        Item { made_on: std::thread::current().id() }
    }
}

fn run() -> String {
    let mut out = String::new();
    macro_rules! ok {
        ($name:literal, $good:expr) => { ok!($name, $good, "") };
        ($name:literal, $good:expr, $detail:expr) => {
            out.push_str(&format!("{} {}{}\n", if $good { "ok" } else { "FAIL" }, $name, $detail))
        };
    }

    // Legal use of SyncVec keeps working; access now goes through guards.
    let sv = SyncVec::from(vec![10u64, 20]);
    ok!("L1 from/len/get", sv.len() == 2 && !sv.is_empty() && sv.get(0).map(|v| *v == 10) == Some(true) && sv.get(1).map(|v| *v == 20) == Some(true));
    ok!("L2 get_uncheck on a present index", sv.get_uncheck(1).map(|v| *v == 20) == Some(true));
    ok!("L3 dirty_ref view", *sv.dirty_ref() == [10, 20] && sv.dirty_ref().as_slice() == [10, 20]);
    ok!("L4 to_vec/contains/eq/clone",
        sv.to_vec() == vec![10, 20] && sv.contains(&10) && !sv.contains(&30) && sv == SyncVec::from(vec![10, 20])
            && sv != SyncVec::from(vec![10]) && sv.clone().to_vec() == vec![10, 20]);
    ok!("L5 Debug", format!("{sv:?}") == "[10, 20]", &format!(" got {sv:?}"));
    ok!("L6 new/with_capacity/with_vec",
        SyncVec::<u64>::new().is_empty() && SyncVec::<u64>::with_capacity(4).is_empty() && SyncVec::with_vec(vec![1u8, 2]).len() == 2);
    let (a, b, c): (SyncVec<u64>, SyncVec<u64>, SyncVec<u64>) = (sync_vec!(), sync_vec!(5u64; 3), sync_vec!(1u64, 2, 3));
    ok!("L6 sync_vec! macro", a.is_empty() && b.to_vec() == vec![5, 5, 5] && c.to_vec() == vec![1, 2, 3]);

    let sv = SyncVec::new();
    sv.push(1u64);
    sv.push_vec(vec![2, 3]);
    sv.insert(0, 0);
    ok!("L7 push/push_vec/insert", sv.to_vec() == vec![0, 1, 2, 3]);
    let last = sv.push_return(9);
    ok!("L8 push_return", *last == 9 && sv.len() == 5);
    drop(last);
    ok!("L9 remove/pop", sv.remove(4) == Some(9) && sv.pop() == Some(3) && sv.to_vec() == vec![0, 1, 2]);
    {
        let mut g = sv.get_mut(1).unwrap();
        *g += 10;
    }
    ok!("L10 get_mut write guard", sv.get(1).map(|v| *v) == Some(11));
    sv.push(4);
    sv.shrink_to_fit();
    sv.clear();
    ok!("L11 clear/shrink_to_fit", sv.is_empty() && sv.get(0).is_none());

    let mut own = SyncVec::from(vec![1u64, 2]);
    own.insert_mut(0, 0);
    own.push_mut(3);
    for v in own.iter_mut() {
        *v *= 2;
    }
    ok!("L12 insert_mut/push_mut/iter_mut", own.to_vec() == vec![0, 2, 4, 6]);
    ok!("L12 remove_mut/pop_mut", own.remove_mut(0) == Some(0) && own.pop_mut() == Some(6) && own.to_vec() == vec![2, 4]);
    let collected: Vec<u64> = own.clone().into_iter().collect();
    ok!("L13 into_iter/into_inner", collected == vec![2, 4] && own.into_inner() == vec![2, 4]);

    let sv = SyncVec::from(vec![1u64, 2, 3]);
    ok!("L14 iter", sv.iter().map(|v| *v).collect::<Vec<_>>() == vec![1, 2, 3] && sv.iter().count() == 3);
    let items: Vec<_> = (&sv).into_iter().collect();
    ok!("L15 items outlive the iterator", items.len() == 3 && items.iter().map(|v| **v).eq([1, 2, 3]));
    drop(items);
    let mut it = sv.iter();
    ok!("L16 size_hint", it.size_hint() == (0, Some(3)) && it.next().is_some() && it.size_hint() == (0, Some(2)));
    drop(it);
    let held = sv.get(0).unwrap();
    ok!("L17 guard reads and releases", *held == 1);
    drop(held);
    sv.push(4);
    ok!("L17 write after release", sv.len() == 4);

    // A writer that arrives between two items goes ahead: each item is released before the next one is asked for,
    // and the iterator itself keeps no lock, so the writer finishes while the iterator is still alive.
    let sv = std::sync::Arc::new(SyncVec::from(vec![1u64, 2, 3, 4]));
    let (start, go) = mpsc::channel::<()>();
    let (done, finished) = mpsc::channel::<()>();
    let writer = {
        let sv = sv.clone();
        std::thread::spawn(move || {
            let _ = go.recv();
            sv.push(5);
            let _ = done.send(());
        })
    };
    let reader = {
        let sv = sv.clone();
        std::thread::spawn(move || {
            let mut it = sv.iter();
            let first = it.next().unwrap();
            let mut seen = vec![*first];
            drop(first);
            let _ = start.send(());
            std::thread::sleep(Duration::from_millis(500));
            let unblocked = finished.try_recv().is_ok();
            seen.extend(it.map(|v| *v));
            (seen, unblocked)
        })
    };
    let (seen, unblocked) = within(reader).unwrap_or((vec![], false));
    ok!("L18 iteration continues while a writer waits", within(writer) == Some(()) && seen == vec![1, 2, 3, 4] && sv.len() == 5);
    ok!("L19 a live iterator does not block a writer", unblocked);

    // Many pushes with concurrent readers and lookups: no deadlock, no lost element.
    let n = if cfg!(miri) { 300 } else { 10_000 };
    let sv = std::sync::Arc::new(SyncVec::from(vec![0u64; 8]));
    let writers: Vec<_> = (0..2)
        .map(|w| {
            let sv = sv.clone();
            std::thread::spawn(move || for i in 0..n as u64 {
                sv.push(w * 100_000 + i);
            })
        })
        .collect();
    let iterating = {
        let sv = sv.clone();
        std::thread::spawn(move || {
            let mut rounds = 0;
            let mut last = 0;
            for _ in 0..20 {
                last = sv.iter().map(|v| *v).count();
                rounds += 1;
            }
            (rounds, last)
        })
    };
    let looking = {
        let sv = sv.clone();
        std::thread::spawn(move || (0..n).filter(|i| sv.get_uncheck(*i).is_some()).count())
    };
    let wrote = writers.into_iter().all(|h| within(h) == Some(()));
    let (rounds, last) = within(iterating).unwrap_or((0, usize::MAX));
    let found = within(looking).unwrap_or(0);
    ok!("L20 concurrent pushes, iteration and lookups",
        wrote && rounds == 20 && last <= 8 + 2 * n && sv.len() == 8 + 2 * n && found >= 8,
        &format!(" len={} rounds={rounds}", sv.len()));

    // CachePackage hands out complete objects; it no longer lends a reference into a growing vector.
    let cache = CachePackage::<Item>::new(4, 1 << 20);
    std::thread::sleep(Duration::from_millis(200));
    let me = std::thread::current().id();
    let first: Vec<Item> = (0..4).map(|_| cache.next()).collect();
    ok!("L21 cache delivers worker-built objects", first.iter().all(|i| i.made_on != me) && first.windows(2).all(|w| w[0].made_on == w[1].made_on));
    let rest: Vec<Item> = (0..16).map(|_| cache.next()).collect();
    let worker = first[0].made_on;
    ok!("L22 cache objects are well formed", rest.iter().all(|i| i.made_on == me || i.made_on == worker) && rest.len() == 16);
    drop(cache);

    // A missing element is reported instead of being read out of bounds.
    let sv = SyncVec::from(vec![10u64, 20]);
    ok!("M1 get_uncheck beyond the end", sv.get_uncheck(5).is_none());
    ok!("M2 get_uncheck on an empty vector", SyncVec::<u64>::new().get_uncheck(0).is_none());
    ok!("M3 get/get_mut/remove beyond the end", sv.get(usize::MAX).is_none() && sv.get_mut(2).is_none() && sv.remove(2).is_none());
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
