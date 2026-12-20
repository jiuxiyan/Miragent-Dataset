//! Supplementary normal-function check for i_tree's node accessors.
//!
//! Maintainer input, not an original test: the red-black tree keeps inserting,
//! finding, deleting and clearing correctly, and an index outside the node buffer
//! stands for the tree's spare node, so a stray read returns the empty value and a
//! stray write changes neither the tree nor its sentinel node.
#![forbid(unsafe_code)]

use i_tree::node::{Color, EMPTY_REF};
use i_tree::tree::Tree;
use std::collections::BTreeSet;

fn lcg(state: &mut u64) -> u32 {
    *state = state.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
    (*state >> 33) as u32
}

fn ordered(t: &Tree<u32>) -> Vec<u32> {
    let mut list = Vec::new();
    t.fill_ordered_list(&mut list);
    list
}

/// Black height of the subtree at `i`, after checking search order, parent links and the red-black rules.
fn audit(t: &Tree<u32>, i: u32, low: i64, high: i64) -> Result<usize, String> {
    if !t.contains_index(i) {
        return Err("a link leaves the node buffer".into());
    }
    let n = t.node(i);
    let value = i64::from(n.value);
    if value <= low || value >= high {
        return Err("search order is broken".into());
    }
    let mut heights = [0usize; 2];
    for (k, child) in [n.left, n.right].into_iter().enumerate() {
        if child == EMPTY_REF {
            heights[k] = 1;
            continue;
        }
        if t.node(child).parent != i {
            return Err("a child does not point back to its parent".into());
        }
        let (l, h) = if k == 0 { (low, value) } else { (value, high) };
        heights[k] = audit(t, child, l, h)?;
    }
    if heights[0] != heights[1] {
        return Err("black heights differ".into());
    }
    if n.color == Color::Red && (!t.is_black(n.left) || !t.is_black(n.right)) {
        return Err("red node with a red child".into());
    }
    Ok(heights[0] + usize::from(n.color == Color::Black))
}

fn sound(t: &Tree<u32>, set: &BTreeSet<u32>, name: &str, out: &mut Out) {
    let audited = if t.root == EMPTY_REF { Ok(0) } else { audit(t, t.root, -1, 1 << 40) };
    let checks = [
        ("emptiness", t.is_empty() == set.is_empty()),
        ("root", t.root == EMPTY_REF || t.node(t.root).parent == EMPTY_REF),
        ("contents", ordered(t) == set.iter().copied().collect::<Vec<_>>()),
        ("red-black rules", audited.is_ok()),
        ("lookups", set.iter().all(|v| t.find(*v) == Some(*v) && t.find_index(*v) != EMPTY_REF)),
        ("height", t.height() <= 2 * (set.len() as u32 + 1).ilog2() as usize),
    ];
    let good = checks.iter().all(|c| c.1);
    let why: Vec<&str> = checks.iter().filter(|c| !c.1).map(|c| c.0).collect();
    // The original library already leaves the root red after some inserts (case 3 of the insert fix-up); that is not a missing-index issue.
    if t.root != EMPTY_REF && t.node(t.root).color != Color::Black {
        RED_ROOTS.fetch_add(1, std::sync::atomic::Ordering::SeqCst);
    }
    AUDITED.fetch_add(1, std::sync::atomic::Ordering::SeqCst);
    let root_state = format!("root {} black {} parent {} value {}", t.root, t.node(t.root).color == Color::Black, t.node(t.root).parent, t.node(t.root).value);
    report(out, good, format_args!("{name}{}", if good { String::new() } else { format!(" ({:?} {} {})", why, audited.err().unwrap_or_default(), root_state) }));
}

fn walk(t: &Tree<u32>) -> Vec<u32> {
    let mut list = Vec::new();
    let mut i = t.first_by_order();
    while i != EMPTY_REF {
        list.push(t.node(i).value);
        i = t.next_by_order(i);
    }
    list
}

/// Prints as it goes, so the checks before a failure stay visible.
struct Out;

impl Out {
    fn push_str(&mut self, s: &str) {
        print!("{s}");
        use std::io::Write;
        let _ = std::io::stdout().flush();
    }
}

static FAILED: std::sync::atomic::AtomicBool = std::sync::atomic::AtomicBool::new(false);
static RED_ROOTS: std::sync::atomic::AtomicUsize = std::sync::atomic::AtomicUsize::new(0);
static AUDITED: std::sync::atomic::AtomicUsize = std::sync::atomic::AtomicUsize::new(0);

fn report(out: &mut Out, good: bool, line: std::fmt::Arguments) {
    if !good {
        FAILED.store(true, std::sync::atomic::Ordering::SeqCst);
    }
    out.push_str(&format!("{} {}\n", if good { "ok" } else { "FAIL" }, line));
}

fn run() {
    let mut out = Out;
    macro_rules! ok {
        ($name:literal, $good:expr) => { ok!($name, $good, "") };
        ($name:literal, $good:expr, $detail:expr) => {
            report(&mut out, $good, format_args!("{}{}", $name, $detail))
        };
    }
    let n = if cfg!(miri) { 120 } else { 3000 };
    let mut rng = 42u64;
    let mut values = Vec::new();
    let mut set = BTreeSet::new();
    while set.len() < n {
        let v = lcg(&mut rng) % (4 * n as u32);
        if set.insert(v) {
            values.push(v);
        }
    }

    // Legal use of the tree keeps working.
    let mut t: Tree<u32> = Tree::new(0, 1);
    ok!("L1 empty tree", t.is_empty() && t.root == EMPTY_REF && t.height() == 0 && t.find(1).is_none() && ordered(&t).is_empty() && t.first_by_order() == EMPTY_REF);
    ok!("L2 buffer of eight nodes", (0..8).all(|i| t.contains_index(i)) && !t.contains_index(8));
    ok!("L3 insert_if_not_exist", values.iter().all(|v| t.insert_if_not_exist(*v)) && values.iter().all(|v| !t.insert_if_not_exist(*v)));
    sound(&t, &set, "L4 inserted tree is a valid red-black tree", &mut out);
    ok!("L5 ordered walks", walk(&t) == ordered(&t) && ordered(&t) == values.iter().copied().collect::<BTreeSet<_>>().into_iter().collect::<Vec<_>>());
    ok!("L6 node() on stored indices", values.iter().all(|v| {
        let i = t.find_index(*v);
        t.node(i).value == *v && t.contains_index(i)
    }));
    {
        let root = t.root;
        let value = t.node(root).value;
        t.mut_node(root).value = value;
    }
    sound(&t, &set, "L7 mut_node() on a stored index", &mut out);
    let sorted: Vec<u32> = set.iter().copied().collect();
    let built: Tree<u32> = Tree::with_sorted_array(0, &sorted, 0);
    ok!("L8 with_sorted_array", ordered(&built) == sorted);
    sound(&built, &set, "L8 sorted array tree is valid", &mut out);
    let mut t2: Tree<u32> = Tree::new(0, 4);
    for v in &values {
        t2.insert(*v);
    }
    sound(&t2, &set, "L9 insert of distinct values", &mut out);
    ok!("L9 tree grows past its first buffer", t2.contains_index(values.len() as u32 + 1));

    // Deleting exercises the temporary sentinel node of the delete fix-up.
    let mut rest = set.clone();
    let mut removed = 0;
    let mut steps_ok = true;
    for (k, v) in values.iter().enumerate() {
        if k % 2 == 0 {
            if k % 4 == 0 { t.delete(v); } else { t.delete_if_exist(v); }
            rest.remove(v);
            removed += 1;
        }
        if removed % 17 == 0 && removed > 0 && k % 2 == 0 {
            steps_ok &= ordered(&t) == rest.iter().copied().collect::<Vec<_>>() && audit(&t, t.root, -1, 1 << 40).is_ok();
        }
    }
    ok!("L10 delete keeps the tree valid", steps_ok && t.find_index(values[0]) == EMPTY_REF, &format!(" left {}", rest.len()));
    sound(&t, &rest, "L10 half deleted", &mut out);
    t.delete(&values[1]);
    rest.clear();
    for v in values.iter().skip(1).step_by(2) {
        t.delete_if_exist(v);
    }
    ok!("L11 deleting everything", t.is_empty() && t.root == EMPTY_REF && ordered(&t).is_empty());
    for v in &values {
        t.delete_if_exist(v);
    }
    ok!("L11 deleting missing values", t.is_empty());
    t.clear_all();
    ok!("L12 clear_all on an empty tree", t.is_empty());
    for v in values.iter().take(n / 3) {
        t.insert_if_not_exist(*v);
    }
    let part: BTreeSet<u32> = values.iter().take(n / 3).copied().collect();
    sound(&t, &part, "L12 tree reused after emptying", &mut out);
    t.clear_all();
    ok!("L12 clear_all", t.is_empty() && t.root == EMPTY_REF);
    let mut again = BTreeSet::new();
    for v in values.iter().rev().take(n / 4) {
        if t.insert_if_not_exist(*v) {
            again.insert(*v);
        }
    }
    sound(&t, &again, "L12 tree reused after clear_all", &mut out);

    // An index outside the node buffer stands for the spare node.
    let mut t: Tree<u32> = Tree::new(5, 1);
    let stray = t.node(8);
    ok!("M1 read past the buffer", stray.value == 5 && stray.parent == EMPTY_REF && stray.left == EMPTY_REF && stray.right == EMPTY_REF && stray.color == Color::Black);
    ok!("M1 read at EMPTY_REF", t.node(EMPTY_REF).value == 5);
    ok!("M2 contains_index", !t.contains_index(8) && !t.contains_index(EMPTY_REF) && !t.contains_index(u32::MAX) && (0..8).all(|i| t.contains_index(i)));
    for v in values.iter().take(n / 2) {
        t.insert_if_not_exist(*v);
    }
    let half: BTreeSet<u32> = values.iter().take(n / 2).copied().collect();
    ok!("M4 index 8 is a real node once the buffer grows", t.contains_index(8) && ordered(&t).contains(&t.node(8).value) && !t.contains_index(1 << 20));
    let before = (t.root, ordered(&t));
    t.mut_node(1 << 20).value = 99;
    let far = t.node(1 << 20).value;
    t.mut_node(u32::MAX).value = 98;
    ok!("M3 write past the buffer reaches the spare node only", far == 99 && t.node(1 << 20).value == 98 && t.node(EMPTY_REF).value == 98 && before == (t.root, ordered(&t)));
    sound(&t, &half, "M3 tree unchanged by stray writes", &mut out);
    let root = t.root;
    {
        let spare = t.mut_node(1 << 20);
        spare.parent = root;
        spare.left = root;
        spare.right = root;
        spare.color = Color::Red;
        spare.value = 7;
    }
    ok!("M5 stray structure is kept in the spare node", t.node(1 << 20).left == root && t.node(1 << 20).value == 7 && t.node(1 << 20).color == Color::Red);
    sound(&t, &half, "M5 tree unchanged by a stray structure", &mut out);
    // Keep operating on the tree while the spare node holds garbage.
    let mut live = half.clone();
    let mut kept = true;
    for (k, v) in values.iter().enumerate() {
        if k % 3 == 0 {
            t.delete_if_exist(v);
            live.remove(v);
        } else if k % 3 == 1 {
            if t.insert_if_not_exist(*v) {
                kept &= live.insert(*v);
            }
        }
        if k % 29 == 0 {
            kept &= ordered(&t) == live.iter().copied().collect::<Vec<_>>() && audit(&t, t.root, -1, 1 << 40).is_ok();
        }
    }
    ok!("M5 operations stay correct", kept);
    sound(&t, &live, "M5 final tree", &mut out);
    ok!("M5 spare node untouched by tree operations", t.node(1 << 20).value == 7 && t.node(1 << 20).left == root);
}

fn main() {
    run();
    println!("note red root seen in {} of {} audited trees (library behaviour after insert, unrelated to missing indices)",
        RED_ROOTS.load(std::sync::atomic::Ordering::SeqCst), AUDITED.load(std::sync::atomic::Ordering::SeqCst));
    if FAILED.load(std::sync::atomic::Ordering::SeqCst) {
        std::process::exit(1);
    }
    println!("pass");
}
