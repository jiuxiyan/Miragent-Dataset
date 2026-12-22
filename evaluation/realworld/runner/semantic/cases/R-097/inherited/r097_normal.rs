// Normal behaviour of InlineArray's public interface that the fix has to keep.
use sized_chunks::InlineArray;
use std::sync::Arc;

#[test]
fn push_pop_remove_index_and_iteration() {
    let mut array: InlineArray<u32, [u32; 8]> = InlineArray::new();
    assert!(array.is_empty());
    assert_eq!(None, array.pop());
    for value in 1..=5 {
        array.push(value);
    }
    assert_eq!(5, array.len());
    assert_eq!(&[1, 2, 3, 4, 5][..], &array[..]);
    assert_eq!(Some(5), array.pop());
    assert_eq!(Some(4), array.remove(3));
    assert_eq!(None, array.remove(3));
    assert_eq!(&[1, 2, 3][..], &array[..]);
    array[0] = 9;
    assert_eq!(&[9, 2, 3][..], &array[..]);
    assert_eq!(vec![9, 2, 3], array.iter().copied().collect::<Vec<u32>>());
    array.insert(1, 5);
    assert_eq!(&[9, 5, 2, 3][..], &array[..]);
}

#[test]
fn owned_elements_are_dropped_exactly_once() {
    let kept = Arc::new(());
    let mut array: InlineArray<Arc<()>, [usize; 4]> = InlineArray::new();
    for _ in 0..3 {
        array.push(Arc::clone(&kept));
    }
    assert_eq!(4, Arc::strong_count(&kept));
    array.clear();
    assert_eq!(0, array.len());
    assert_eq!(1, Arc::strong_count(&kept));
    array.push(Arc::clone(&kept));
    array.push(Arc::clone(&kept));
    let moved = array.pop();
    assert_eq!(3, Arc::strong_count(&kept));
    drop(moved);
    drop(array);
    assert_eq!(1, Arc::strong_count(&kept));
}

#[test]
fn collect_clone_and_split_keep_contents() {
    let array: InlineArray<i64, [i64; 16]> = (0..10).collect();
    assert_eq!(10, array.len());
    let copy = array.clone();
    assert_eq!(&array[..], &copy[..]);
    let mut front = array;
    let back = front.split_off(7);
    assert_eq!(&[0, 1, 2, 3, 4, 5, 6][..], &front[..]);
    assert_eq!(&[7, 8, 9][..], &back[..]);
    let mut both: InlineArray<i64, [i64; 16]> = InlineArray::new();
    both.extend(front.iter());
    both.extend(back.iter());
    assert_eq!(&copy[..], &both[..]);
}
