#![forbid(unsafe_code)]
// B248 r28 defect bin #3: corroborate that the fallible entry point carries the same hole, so
// the finding is not an artefact of one method. Two differences from bin #1 on purpose:
//   * the `try_map` entry point instead of `map`;
//   * built on `ARefss`, i.e. the Send + Sync surface, to show both surfaces are affected.
// In 0.6.1 both `ARefs::try_map` and `ARefss::try_map` gained `V: Send` / `V: Send + Sync`.
//   0.6.0 -> compiles and runs, Miri reports the concurrent unsynchronised write.
//   0.6.1 -> E0277 at the try_map call.
use reffers::ARefss;
use std::cell::Cell;
use std::thread;

fn main() {
    let cell: &'static Cell<u32> = Box::leak(Box::new(Cell::new(21)));
    let owner: &'static u32 = Box::leak(Box::new(0u32));
    let smuggled: ARefss<Cell<u32>> = match ARefss::<u32>::from(owner)
        .try_map(|_| Ok::<&Cell<u32>, ()>(cell))
    {
        Ok(v) => v,
        Err(_) => return,
    };

    // `ARefss` is Send + Sync unconditionally, so a shared reference may be handed to a thread
    // even though the target `Cell<u32>` is !Sync.
    thread::scope(|sc| {
        let r = &smuggled;
        sc.spawn(move || {
            for i in 0..32u32 {
                r.set(i);
            }
        });
        for i in 0..32u32 {
            smuggled.set(100 + i);
        }
    });

    println!("try_map_leak observed {}", cell.get());
}
