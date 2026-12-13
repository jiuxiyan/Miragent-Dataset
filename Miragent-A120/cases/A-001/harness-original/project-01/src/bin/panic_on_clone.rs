//! 0.3.3 RUSTSEC-style trigger: push_front rotates `start`, then Clone panics
//! before the slot write. On unwind the queue Drop visits the uninitialized
//! slot through the rotated start and drops an uninitialized Bomb.
use std::panic::{catch_unwind, AssertUnwindSafe};
use std::sync::atomic::{AtomicBool, Ordering};

use array_queue::ArrayQueue;

static FIRED: AtomicBool = AtomicBool::new(false);

struct Bomb {
    id: usize,
    // Heap allocation gives Drop a validity anchor: dropping an uninitialized
    // String uses uninitialized pointer/len bytes and is caught by Miri.
    heap: String,
}

impl Clone for Bomb {
    fn clone(&self) -> Self {
        if self.id == 1 && !FIRED.swap(true, Ordering::SeqCst) {
            panic!("clone boom");
        }
        Bomb {
            id: self.id,
            heap: self.heap.clone(),
        }
    }
}

impl Drop for Bomb {
    fn drop(&mut self) {
        // Observe the String state so uninitialized memory is actually used.
        let _ = self.heap.len();
    }
}

fn main() {
    let result = catch_unwind(AssertUnwindSafe(|| {
        let mut q: ArrayQueue<[Bomb; 2]> = ArrayQueue::new();
        q.push_back(&Bomb {
            id: 0,
            heap: "x".repeat(32),
        })
        .unwrap();
        // start rotates to slot 1 first; the Clone then panics, so slot 1 is
        // never written while length stays 1. The queue drops inside unwind.
        let _ = q.push_front(&Bomb {
            id: 1,
            heap: "y".repeat(32),
        });
    }));
    assert!(result.is_err(), "push_front Clone was expected to panic");
    println!("B175_033_PANIC_FRONT_UNWIND_DONE");
}
