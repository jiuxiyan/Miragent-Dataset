//! 0.3.3 control: identical lifecycle with a non-panicking Clone.
use array_queue::ArrayQueue;

#[derive(Debug)]
struct Quiet {
    id: usize,
    heap: String,
}

impl Clone for Quiet {
    fn clone(&self) -> Self {
        Quiet {
            id: self.id,
            heap: self.heap.clone(),
        }
    }
}

fn main() {
    let mut q: ArrayQueue<[Quiet; 2]> = ArrayQueue::new();
    q.push_back(&Quiet {
        id: 0,
        heap: "a".repeat(16),
    })
    .unwrap();
    q.push_front(&Quiet {
        id: 1,
        heap: "b".repeat(16),
    })
    .unwrap();
    assert_eq!(q.len(), 2);
    assert_eq!(q.first().unwrap().id, 1);
    assert_eq!(q.last().unwrap().id, 0);
    // Rotate across the ring edges.
    assert_eq!(q.pop_front().unwrap().id, 1);
    q.push_back(&Quiet {
        id: 2,
        heap: "c".repeat(16),
    })
    .unwrap();
    assert_eq!(q.len(), 2);
    drop(q);
    println!("B175_033_CONTROL_DONE");
}
