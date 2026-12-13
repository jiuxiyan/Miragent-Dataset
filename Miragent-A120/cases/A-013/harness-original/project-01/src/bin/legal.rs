// B224 benign control harness: only valid bool bytes (0 and 1) are read.
// The explicit unsafe block compiles on BOTH endpoints (on 0.8.4 read_scalar is safe, and an
// unsafe block around a safe call is permitted; on 2.0.0 the block is required).
fn main() {
    let false_bytes = [0u8];
    let true_bytes = [1u8];
    let bf: bool = unsafe { flatbuffers::read_scalar::<bool>(&false_bytes[..]) };
    let bt: bool = unsafe { flatbuffers::read_scalar::<bool>(&true_bytes[..]) };
    assert!(!bf && bt);
    println!("B224_LEGAL_CLEAN");
}
