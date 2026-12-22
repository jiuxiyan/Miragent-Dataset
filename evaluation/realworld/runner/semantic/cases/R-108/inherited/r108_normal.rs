// Normal behaviour of insert_many that the fix has to keep.
use insert_many::InsertMany;

#[test]
fn insert_at_front_middle_and_end() {
    let mut v = vec![4, 5, 6];
    v.insert_many(0, vec![1, 2, 3]);
    v.insert_many(6, [7, 8, 9].iter().cloned());
    assert_eq!(v, vec![1, 2, 3, 4, 5, 6, 7, 8, 9]);

    let mut v = vec![1, 9];
    v.insert_many(1, [2, 3, 4, 5].iter().cloned());
    v.insert_many(5, vec![6, 7, 8]);
    assert_eq!(v, vec![1, 2, 3, 4, 5, 6, 7, 8, 9]);

    let mut v: Vec<u32> = Vec::new();
    v.insert_many(0, vec![1, 2]);
    v.insert_many(2, vec![3]);
    assert_eq!(v, vec![1, 2, 3]);
}

#[test]
fn inserting_nothing_leaves_the_vector() {
    let mut v = vec![1, 2, 3];
    let ptr = v.as_ptr();
    v.insert_many(1, std::iter::empty::<u32>());
    v.insert_many(3, Vec::<u32>::new());
    assert_eq!(v, vec![1, 2, 3]);
    assert_eq!(v.as_ptr(), ptr);
}

#[test]
fn inserted_elements_own_their_memory() {
    let mut v = vec![String::from("d")];
    v.insert_many(0, vec![String::from("a"), String::from("b")]);
    v.insert_many(2, vec![String::from("c")]);
    let words: Vec<&str> = v.iter().map(|s| s.as_str()).collect();
    assert_eq!(words, ["a", "b", "c", "d"]);
    v.insert_many(4, vec![String::from("e")]);
    assert_eq!(v.len(), 5);
    assert_eq!(v[4], "e");
    assert_eq!(v.remove(0), "a");
    let joined: String = v.into_iter().collect();
    assert_eq!(joined, "bcde");
}

#[test]
fn index_past_the_length_panics_before_anything_is_inserted() {
    let mut v = vec![1, 2, 3];
    let result = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| {
        v.insert_many(4, vec![9]);
    }));
    assert!(result.is_err());
    assert_eq!(v, vec![1, 2, 3]);
}
