#![forbid(unsafe_code)]
use crossbeam_queue::SegQueue;

fn main() {
    // Legal use: T = u32, so a zero-initialised slot is a valid value.
    let q: SegQueue<u32> = SegQueue::new();
    for i in 0..4u32 {
        q.push(i);
    }
    let mut got = Vec::new();
    while let Ok(v) = q.pop() {
        got.push(v);
    }
    got.sort();
    assert_eq!(got, vec![0, 1, 2, 3]);
    println!("crossbeam-queue control clean: {:?}", got);
}
