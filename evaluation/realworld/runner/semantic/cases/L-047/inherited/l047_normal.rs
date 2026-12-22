// Normal behaviour of through::through and through::through_and that the fix has to keep.
use through::{through, through_and};

#[test]
fn through_replaces_the_referenced_value() {
    let mut s = String::from("Hello");
    through(&mut s, |mut s| {
        s.push_str(" World!");
        s
    });
    assert_eq!(s, "Hello World!");

    let mut n = 7u32;
    through(&mut n, |n| n + 1);
    assert_eq!(n, 8);
}

#[test]
fn through_changes_the_value_and_frees_the_old_one() {
    let mut v = vec![1, 2, 3];
    through(&mut v, |v| v.into_iter().map(|x| x * 2).collect::<Vec<u32>>());
    assert_eq!(v, vec![2, 4, 6]);

    let mut s = String::from("old");
    through(&mut s, |_| String::from("new"));
    assert_eq!(s, "new");
}

#[test]
fn through_and_returns_the_output() {
    let mut s = String::from("a");
    let out = through_and(&mut s, |s| {
        let len = s.len();
        (s + "b", len)
    });
    assert_eq!(out, 1);
    assert_eq!(s, "ab");

    let mut v: Vec<u32> = Vec::new();
    let count = through_and(&mut v, |v| {
        let grown: Vec<u32> = v.into_iter().chain(1..=3).collect();
        let n = grown.len();
        (grown, n)
    });
    assert_eq!(count, 3);
    assert_eq!(v, vec![1, 2, 3]);
}
