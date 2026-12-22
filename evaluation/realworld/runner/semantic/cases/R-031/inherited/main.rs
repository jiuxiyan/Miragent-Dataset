#![forbid(unsafe_code)]
#[cfg(not(feature="keyed"))]
fn lookup(k: u32) -> (Option<u32>,Option<u32>) {
    let mut t=i_tree::tree::Tree::new(0u32,8);
    t.insert(k);
    (t.find(k),t.find(k+1))
}
#[cfg(feature="keyed")]
fn lookup(k: u32) -> (Option<u32>,Option<u32>) {
    use i_tree::{key::{exp::KeyExpCollection,tree::KeyExpTree},ExpiredKey};
    #[derive(Clone,Copy,PartialEq,Eq,PartialOrd,Ord)]
    struct Key(u32);
    impl ExpiredKey<u32> for Key { fn expiration(&self) -> u32 {200} }
    let mut t=KeyExpTree::<Key,u32,u32>::new(8);
    t.insert(Key(k),k,1);
    (t.get_value(1,Key(k)),t.get_value(1,Key(k+1)))
}
fn main() {
    let value=lookup(23);
    assert_eq!(value,(Some(23),None));
    println!("present");
}
