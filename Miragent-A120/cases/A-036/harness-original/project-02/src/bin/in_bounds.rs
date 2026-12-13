#![forbid(unsafe_code)]
use i_tree::node::Node;
use i_tree::tree::Tree;

fn main() {
    // capacity is clamped to at least 8 inside Store::new, so indices 0..8 are live.
    let mut t: Tree<u32> = Tree::new(0u32, 1);
    t.insert_root(7);
    let root = t.root;
    let inside: &Node<u32> = t.node(root);
    assert_eq!(inside.value, 7);
    println!("i_tree in-bounds accessor clean: {}", inside.value);
}
