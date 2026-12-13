#![forbid(unsafe_code)]
// B248 r28 defect bin #2 (Send half, no interior mutability involved).
// `ARefs<'a, V>` carries an unconditional `unsafe impl Send`, while `ARefs::map` in the
// affected releases imposed no `V: Send` bound. A `Rc<u32>` (!Send) can therefore be placed
// inside a value the compiler treats as Send, and moved into another thread.
// `ARefs` is deliberately NOT Sync, so this bin moves the value instead of sharing a
// reference: that keeps the only unsound mechanism in play the missing Send bound.
// Both threads then clone and drop the same non-atomic refcount.
//   0.6.0 -> compiles and runs, Miri reports the refcount race.
//   0.6.1 -> `V: ?Sized + Send` rejects the map call (E0277), nothing executes.
use reffers::ARefs;
use std::rc::Rc;
use std::thread;

fn main() {
    let victim: &'static Rc<u32> = Box::leak(Box::new(Rc::new(64)));
    let owner: &'static u32 = Box::leak(Box::new(0u32));
    // Smuggle the !Send Rc into a value the compiler treats as Send, then move it.
    let smuggled: ARefs<Rc<u32>> = ARefs::from(owner).map(|_| victim);

    thread::scope(|sc| {
        sc.spawn(move || {
            for _ in 0..32 {
                let c = Rc::clone(&*smuggled);
                drop(c);
            }
        });
        for _ in 0..32 {
            let c = Rc::clone(victim);
            drop(c);
        }
    });

    println!("rc_smuggle final rc={}", Rc::strong_count(victim));
}
