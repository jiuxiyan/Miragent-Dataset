#![forbid(unsafe_code)]
// Safe-only surface: drive HashMap through with_capacity and many inserts so the
// table repeatedly runs fallible_with_capacity (new_uninitialized then fill_empty).
// new_uninitialized is never exposed publicly; a safe client only ever sees the
// filled table. Probe whether default Stacked Borrows can observe any UB here.
use hashbrown::HashMap;

fn main() {
    let mut m: HashMap<i32, i32> = HashMap::new();
    for i in 0..2000i32 {
        m.insert(i, i.wrapping_mul(2));
    }
    let mut c = HashMap::with_capacity(512);
    for i in 0..1000i32 {
        c.insert(i, i + 7);
    }
    let mut shrink: HashMap<u64, u64> = HashMap::with_capacity(4096);
    for i in 0..3000u64 {
        shrink.insert(i, i ^ 0x9e3779b97f4a7c15);
    }
    shrink.shrink_to(8);
    let checksum: i64 = m.values().map(|x| *x as i64).sum::<i64>()
        + c.values().map(|x| *x as i64).sum::<i64>()
        + shrink.len() as i64;
    assert_eq!(m.len(), 2000);
    assert_eq!(c.len(), 1000);
    assert_eq!(shrink.len(), 3000);
    println!("B233_SAFE_HASHMAP_GROW_CLEAN checksum={}", checksum);
}
