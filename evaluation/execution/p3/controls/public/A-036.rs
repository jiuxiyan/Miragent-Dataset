#![forbid(unsafe_code)]
// Compare one observable collection operation, without assuming that the two
// tree interfaces or their representation are interchangeable.
#[cfg(not(feature = "keyed"))]
fn observe(value: u32) -> Option<u32> {
    use i_tree::tree::Tree;
    let mut tree = Tree::new(0u32, 8);
    assert!(tree.is_empty());
    tree.insert(value);
    assert!(!tree.is_empty());
    tree.find(value)
}

#[cfg(feature = "keyed")]
fn observe(value: u32) -> Option<u32> {
    use i_tree::{
        key::{exp::KeyExpCollection, tree::KeyExpTree},
        ExpiredKey,
    };
    #[derive(Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
    struct Key(u32);
    impl ExpiredKey<u32> for Key {
        fn expiration(&self) -> u32 {
            100
        }
    }
    let mut tree = KeyExpTree::<Key, u32, u32>::new(8);
    assert!(tree.is_empty());
    tree.insert(Key(value), value, 1);
    assert!(!tree.is_empty());
    tree.get_value(1, Key(value))
}

fn main() {
    let found = observe(7);
    assert_eq!(found, Some(7));
    println!("singleton={found:?}");
}
