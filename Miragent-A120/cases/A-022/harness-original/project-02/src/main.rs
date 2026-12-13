use simd_json::{Node, StaticNode};
use simd_json_derive::{Deserialize, Tape};

#[derive(Debug, PartialEq, Deserialize)]
struct Demo {
    label: String,
    count: u64,
}

fn main() -> Result<(), simd_json::Error> {
    // Hand-built tape: Object with 2 keys, then alternating key/value nodes.
    // Bypasses the SIMD parser (unavailable under Miri) and drives the
    // proc-macro-generated from_tape directly.
    let nodes = vec![
        Node::Object(2, 4),
        Node::String("label"),
        Node::String("miri"),
        Node::String("count"),
        Node::Static(StaticNode::U64(7)),
    ];
    let mut tape: Tape = nodes.into_iter().peekable();
    let demo = Demo::from_tape(&mut tape)?;
    assert_eq!(demo, Demo { label: String::from("miri"), count: 7 });
    println!("{}:{}", demo.label, demo.count);
    Ok(())
}
