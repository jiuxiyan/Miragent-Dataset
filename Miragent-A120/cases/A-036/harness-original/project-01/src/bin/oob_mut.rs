#![forbid(unsafe_code)]
use i_tree::tree::Tree;

fn main() {
    let mut t: Tree<u32> = Tree::new(0u32, 1);
    t.insert_root(7);
    let root = t.root;
    assert_eq!(t.node(root).value, 7);
    // Index 8 is one past the 8-node buffer; the safe mut accessor forwards it to
    // get_unchecked_mut, so the write lands outside the allocation.
    t.mut_node(8).value = 99;
    println!("i_tree OOB node value write: {}", t.node(8).value);
}
