#![forbid(unsafe_code)]
// B248 r28 defect bin #1 (advisory-matching shape, Sync half).
// RUSTSEC-2020-0094: `ARefss<'a, V>` carries `unsafe impl Send` + `unsafe impl Sync` for every
// `V`, while `ARefss::map` in the affected releases imposes no bound on `V`. A value the
// compiler believes is Send + Sync can therefore be given a !Sync target.
//
// The owner here is a `&'static u32` (AReffic, Send + Sync, one pointer, no allocation to free),
// and the mapped target is a `&'static Cell<u32>` obtained through the safe `Box::leak`.
// `Cell<u32>` is Send but !Sync: two threads writing through it is exactly the data race the
// advisory describes, and no unsafe code appears anywhere in this program.
//   0.6.0 -> no bound, compiles and runs, Miri reports the concurrent unsynchronised write.
//   0.6.1 -> `V: ?Sized + Send + Sync` rejects the map call (E0277), nothing executes.
use reffers::ARefss;
use std::cell::Cell;
use std::thread;

fn main() {
    let cell: &'static Cell<u32> = Box::leak(Box::new(Cell::new(5)));
    let owner: &'static u32 = Box::leak(Box::new(0u32));
    let base: ARefss<u32> = ARefss::from(owner);
    // The map closure ignores the owner and hands back the leaked cell: `ARefss<Cell<u32>>`
    // must not exist, because `Cell<u32>` is not Sync.
    let smuggled: ARefss<Cell<u32>> = base.map(|_| cell);

    thread::scope(|sc| {
        let r = &smuggled;
        sc.spawn(move || {
            r.set(9);
        });
        smuggled.set(11);
    });

    println!("sync_leak observed {}", cell.get());
}
