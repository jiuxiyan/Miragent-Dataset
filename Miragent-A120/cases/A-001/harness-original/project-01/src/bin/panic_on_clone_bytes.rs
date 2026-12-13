//! 0.3.3 second trigger: byte-array payload so construction-time validity is
//! not the first error. The Clone panic rotates `start` before any slot write;
//! queue Drop during unwind then moves an uninitialized element and reads its
//! bytes inside Drop, surfacing the panic-safety uninitialized-drop itself.
use std::panic::{catch_unwind, AssertUnwindSafe};
use std::sync::atomic::{AtomicBool, Ordering};

use array_queue::ArrayQueue;

static FIRED: AtomicBool = AtomicBool::new(false);

struct Bomb {
    buf: [u8; 16],
    trigger: bool,
}

impl Clone for Bomb {
    fn clone(&self) -> Self {
        if self.trigger && !FIRED.swap(true, Ordering::SeqCst) {
            panic!("clone boom bytes");
        }
        Bomb {
            buf: self.buf,
            trigger: self.trigger,
        }
    }
}

impl Drop for Bomb {
    fn drop(&mut self) {
        // Force a value-level observation of (possibly uninitialized) bytes.
        let mut acc: u32 = 0;
        for b in &self.buf {
            acc = acc.wrapping_add(u32::from(*b));
        }
        if acc == 0xFFFF_FFFF {
            println!("unreachable");
        }
    }
}

fn main() {
    let result = catch_unwind(AssertUnwindSafe(|| {
        let mut q: ArrayQueue<[Bomb; 2]> = ArrayQueue::new();
        q.push_back(&Bomb {
            buf: [7u8; 16],
            trigger: false,
        })
        .unwrap();
        let _ = q.push_front(&Bomb {
            buf: [9u8; 16],
            trigger: true,
        });
    }));
    assert!(result.is_err(), "push_front Clone was expected to panic");
    println!("B175_033_PANIC_FRONT_BYTES_UNWIND_DONE");
}
