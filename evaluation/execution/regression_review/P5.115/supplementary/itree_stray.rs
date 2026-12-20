//! Supplementary contrast check for i_tree's node accessors.
//!
//! Maintainer input, not an original test. It is written against the API that the
//! original library and both revisions share: a write through an index outside the
//! node buffer must not change any node of the buffer, and the tree must keep
//! answering lookups afterwards.
#![forbid(unsafe_code)]
use i_tree::tree::Tree;

fn values(t: &Tree<u32>) -> Vec<u32> {
    // Store::new clamps the capacity to at least 8, so indices 0..8 all lie inside the buffer.
    (0..8u32).map(|i| t.node(i).value).collect()
}

fn main() {
    let mut t: Tree<u32> = Tree::new(0u32, 1);
    t.insert_root(7);
    let root = t.root;
    let before = values(&t);
    // Index 8 is one past the buffer.
    t.mut_node(8).value = 99;
    let after = values(&t);
    let untouched = before == after;
    let lookups = t.node(root).value == 7 && t.find(7) == Some(7) && t.find(99).is_none();
    println!("{} S1 a stray write leaves every node of the buffer unchanged", if untouched { "ok" } else { "FAIL" });
    println!("{} S2 the tree still answers lookups", if lookups { "ok" } else { "FAIL" });
    if !(untouched && lookups) {
        std::process::exit(1);
    }
    println!("pass");
}
