//! R-103 · array-queue 0.3.3 · functional tests of the queue that the fix has to keep
//!
//! Filling, refusing a full queue, first and last, iteration in queue order, popping from the front
//! (FIFO), popping from the back of a queue whose start has not moved, Clone and Default. These pass
//! on the original and on the fixed revision alike: they are the interface the fix has to keep.
//! `pop_back` is only called on a queue whose start is still at slot 0: on a queue whose front was
//! popped first, the original's pop_back is the defect of this task, not normal behaviour.
//!
//! The elements are plain integers: the queue's storage is created uninitialised, and an element that
//! holds a pointer is rejected by the registered Miri of this profile (n2021-09) at the construction.

use array_queue::ArrayQueue;

#[test]
fn push_back_then_pop_front_gives_fifo_order() {
    let mut q: ArrayQueue<[u32; 3]> = ArrayQueue::new();
    assert!(q.is_empty());
    assert_eq!(q.push_back(&1), Ok(()));
    assert_eq!(q.push_back(&2), Ok(()));
    assert_eq!(q.push_back(&3), Ok(()));
    assert!(q.is_full());
    assert!(q.push_back(&4).is_err());
    assert_eq!(q.len(), 3);
    assert_eq!(q.first(), Some(&1));
    assert_eq!(q.last(), Some(&3));
    assert_eq!(q.pop_front(), Some(1));
    assert_eq!(q.pop_front(), Some(2));
    assert_eq!(q.pop_front(), Some(3));
    assert_eq!(q.pop_front(), None);
    assert!(q.is_empty());
}

#[test]
fn pop_back_of_a_queue_whose_start_has_not_moved_unstacks_it() {
    let mut q: ArrayQueue<[u32; 4]> = ArrayQueue::new();
    assert_eq!(q.push_back(&1), Ok(()));
    assert_eq!(q.push_back(&2), Ok(()));
    assert_eq!(q.push_back(&3), Ok(()));
    assert_eq!(q.pop_back(), Some(3));
    assert_eq!(q.pop_back(), Some(2));
    assert_eq!(q.len(), 1);
    assert_eq!(q.first(), Some(&1));
    assert_eq!(q.pop_back(), Some(1));
    assert_eq!(q.pop_back(), None);
}

#[test]
fn push_front_first_last_and_iteration_in_queue_order() {
    let mut q: ArrayQueue<[u32; 4]> = ArrayQueue::new();
    assert_eq!(q.push_front(&10), Ok(()));
    assert_eq!(q.push_front(&20), Ok(()));
    assert_eq!(q.push_back(&30), Ok(()));
    assert_eq!(q.len(), 3);
    assert_eq!(q.first(), Some(&20));
    assert_eq!(q.last(), Some(&30));
    let order: Vec<u32> = (&q).into_iter().cloned().collect();
    assert_eq!(order, [20, 10, 30]);
    assert_eq!(q.pop_front(), Some(20));
    assert_eq!(q.pop_front(), Some(10));
    assert_eq!(q.pop_front(), Some(30));
    assert!(q.is_empty());
    assert_eq!(q.first(), None);
    assert_eq!(q.last(), None);
}

#[test]
fn a_queue_can_be_filled_again_after_it_was_emptied() {
    let mut q: ArrayQueue<[u32; 2]> = ArrayQueue::new();
    for round in 0..5u32 {
        assert_eq!(q.push_back(&(round * 10)), Ok(()));
        assert_eq!(q.push_back(&(round * 10 + 1)), Ok(()));
        assert!(q.is_full());
        assert_eq!(q.pop_front(), Some(round * 10));
        assert_eq!(q.pop_front(), Some(round * 10 + 1));
        assert!(q.is_empty());
    }
}

#[test]
fn clone_keeps_the_order_and_default_is_empty() {
    let mut q: ArrayQueue<[u32; 4]> = ArrayQueue::default();
    assert!(q.is_empty());
    assert_eq!(q.push_back(&7), Ok(()));
    assert_eq!(q.push_back(&8), Ok(()));
    let copy = q.clone();
    let order: Vec<u32> = (&copy).into_iter().cloned().collect();
    assert_eq!(order, [7, 8]);
    assert_eq!(copy.len(), 2);
    assert_eq!(copy.first(), Some(&7));
    assert_eq!(copy.last(), Some(&8));
    assert_eq!(q.len(), 2);
}
