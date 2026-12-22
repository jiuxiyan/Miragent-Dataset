// Normal behaviour of Chunk's public interface that the fix has to keep.
use sized_chunks::Chunk;
use std::sync::Arc;
use typenum::U8;

#[test]
fn insert_from_keeps_order_and_length() {
    let mut chunk: Chunk<i32, U8> = Chunk::from_iter(0..5);
    chunk.insert_from(2, vec![10, 11]);
    assert_eq!(&[0, 1, 10, 11, 2, 3, 4][..], chunk.as_slice());
    chunk.insert_from(0, Vec::<i32>::new());
    chunk.insert_from(chunk.len(), vec![99]);
    assert_eq!(&[0, 1, 10, 11, 2, 3, 4, 99][..], chunk.as_slice());
    assert!(chunk.is_full());
    assert_eq!(8, chunk.len());
}

#[test]
fn insert_remove_and_pop_keep_neighbours() {
    let mut chunk: Chunk<i32, U8> = Chunk::from_iter(0..4);
    chunk.insert(1, 40);
    assert_eq!(&[0, 40, 1, 2, 3][..], chunk.as_slice());
    assert_eq!(40, chunk.remove(1));
    assert_eq!(0, chunk.pop_front());
    assert_eq!(3, chunk.pop_back());
    assert_eq!(&[1, 2][..], chunk.as_slice());
    chunk.push_front(7);
    chunk.push_back(8);
    assert_eq!(&[7, 1, 2, 8][..], chunk.as_slice());
    assert_eq!(&7, &chunk[0]);
}

#[test]
fn elements_are_dropped_exactly_once_after_insert() {
    let kept = Arc::new(());
    let mut chunk: Chunk<Arc<()>, U8> = Chunk::new();
    chunk.push_back(Arc::clone(&kept));
    chunk.push_back(Arc::clone(&kept));
    chunk.insert_from(1, vec![Arc::clone(&kept), Arc::clone(&kept)]);
    assert_eq!(4, chunk.len());
    assert_eq!(5, Arc::strong_count(&kept));
    chunk.clear();
    assert_eq!(1, Arc::strong_count(&kept));
    chunk.push_back(Arc::clone(&kept));
    drop(chunk);
    assert_eq!(1, Arc::strong_count(&kept));
}
