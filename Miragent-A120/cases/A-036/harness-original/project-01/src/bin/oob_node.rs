#![forbid(unsafe_code)]
use i_tree::node::Node;
use i_tree::tree::Tree;

fn main() {
    // capacity is clamped to at least 8 inside Store::new, so the node buffer holds 8 nodes.
    let mut t: Tree<u32> = Tree::new(0u32, 1);
    t.insert_root(7);
    let root = t.root;
    let inside: &Node<u32> = t.node(root);
    assert_eq!(inside.value, 7);
    // Index 8 is one past the 8-node buffer; the safe accessor forwards it to get_unchecked.
    let oob: &Node<u32> = t.node(8);
    println!("i_tree OOB node value read: {}", oob.value);
}
